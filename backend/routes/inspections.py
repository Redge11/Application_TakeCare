"""CRUD et cycle de vie des inspections : /api/inspections.

Une inspection est créée soit :
- depuis un véhicule connu de la base (vehicle_id) → checklist personnalisée
  avec les problèmes connus, soit
- depuis les champs libres de l'annonce → checklist de base universelle.

Chaque point de contrôle (InspectionItem) peut être mis à jour avec un statut
parmi : conforme / a_surveiller / probleme / non_verifie / non_applicable,
un commentaire, et des photos (upload multipart).
"""

import os
import uuid

from flask import Blueprint, jsonify, request, send_from_directory
from werkzeug.utils import secure_filename

from models import Inspection, InspectionItem, ITEM_STATUSES, Vehicle, db
from services.checklist import build_base_items, build_specific_items
from services.validators import ValidationError, as_int, require

bp = Blueprint("inspections", __name__)

ALLOWED_PHOTO_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}


# ---------------------------------------------------------------------------
# Sérialisation
# ---------------------------------------------------------------------------

def serialize_summary(insp: Inspection) -> dict:
    counts = {s: 0 for s in ITEM_STATUSES}
    for item in insp.items:
        counts[item.status] += 1
    return {
        "id": insp.id,
        "brand_name": insp.brand_name,
        "model_name": insp.model_name,
        "generation": insp.generation,
        "year": insp.year,
        "engine_name": insp.engine_name,
        "fuel": insp.fuel,
        "gearbox": insp.gearbox,
        "power_hp": insp.power_hp,
        "mileage_km": insp.mileage_km,
        "price_eur": insp.price_eur,
        "status": insp.status,
        "created_at": insp.created_at.isoformat(),
        "updated_at": insp.updated_at.isoformat(),
        "counts": counts,
        "total_items": len(insp.items),
    }


def serialize_detail(insp: Inspection) -> dict:
    data = serialize_summary(insp)
    data["items"] = [
        {
            "id": item.id,
            "category": item.category,
            "label": item.label,
            "help_text": item.help_text,
            "status": item.status,
            "comment": item.comment,
            "photos": [{"id": p.id, "url": f"/api/uploads/{p.filename}"} for p in item.photos],
        } for item in insp.items
    ]
    return data


# ---------------------------------------------------------------------------
# CRUD
# ---------------------------------------------------------------------------

@bp.get("/inspections")
def list_inspections():
    status_filter = request.args.get("status")
    query = Inspection.query.order_by(Inspection.created_at.desc())
    if status_filter:
        query = query.filter_by(status=status_filter)
    return jsonify([serialize_summary(i) for i in query.all()])


@bp.post("/inspections")
def create_inspection():
    data = request.get_json(silent=True) or {}
    vehicle = None
    if data.get("vehicle_id") not in (None, ""):
        vehicle = Vehicle.query.get(as_int(data["vehicle_id"], "vehicle_id"))
        if vehicle is None:
            return jsonify({"error": "Véhicule introuvable."}), 404
    else:
        # Sans véhicule connu, l'annonce saisie est obligatoire
        try:
            require(data, "brand_name", "model_name")
        except ValidationError as exc:
            return jsonify({"error": str(exc)}), 400

    inspection = Inspection(
        vehicle_id=vehicle.id if vehicle else None,
        brand_name=(vehicle.car_model.brand.name if vehicle else data["brand_name"]).strip(),
        model_name=(vehicle.car_model.name if vehicle else data["model_name"]).strip(),
        generation=(vehicle.car_model.generation if vehicle else (data.get("generation") or "") or None),
        year=as_int(data["year"], "year") if data.get("year") not in (None, "") else (vehicle.car_model.year_start if vehicle else None),
        engine_name=(vehicle.engine_name if vehicle else (data.get("engine_name") or "") or None),
        fuel=(vehicle.fuel if vehicle else (data.get("fuel") or "") or None),
        gearbox=(vehicle.gearbox if vehicle else (data.get("gearbox") or "") or None),
        power_hp=vehicle.power_hp if vehicle else None,
        mileage_km=as_int(data["mileage_km"], "mileage_km") if data.get("mileage_km") not in (None, "") else None,
        price_eur=as_int(data["price_eur"], "price_eur") if data.get("price_eur") not in (None, "") else None,
        status="en_cours",
    )
    db.session.add(inspection)
    db.session.flush()  # obtient inspection.id avant de créer les points

    if vehicle is not None:
        from .vehicles import vehicle_issues  # import tardif (évite la boucle)
        checklist = build_base_items() + build_specific_items(vehicle_issues(vehicle))
    else:
        checklist = build_base_items()

    for point in checklist:
        db.session.add(InspectionItem(
            inspection_id=inspection.id,
            category=point["category"],
            label=point["label"],
            help_text=point["help_text"],
            status="non_verifie",
        ))
    db.session.commit()
    return jsonify(serialize_detail(inspection)), 201


@bp.get("/inspections/<int:inspection_id>")
def get_inspection(inspection_id: int):
    inspection = Inspection.query.get(inspection_id)
    if inspection is None:
        return jsonify({"error": "Inspection introuvable."}), 404
    return jsonify(serialize_detail(inspection))


@bp.put("/inspections/<int:inspection_id>")
def update_inspection(inspection_id: int):
    inspection = Inspection.query.get(inspection_id)
    if inspection is None:
        return jsonify({"error": "Inspection introuvable."}), 404
    data = request.get_json(silent=True) or {}
    try:
        if data.get("status") in ("en_cours", "terminee"):
            inspection.status = data["status"]
        if data.get("mileage_km") not in (None, ""):
            inspection.mileage_km = as_int(data["mileage_km"], "mileage_km")
        if data.get("price_eur") not in (None, ""):
            inspection.price_eur = as_int(data["price_eur"], "price_eur")
        if "comment" in data:
            pass  # les commentaires vivent sur les points de contrôle
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    db.session.commit()
    return jsonify(serialize_detail(inspection))


@bp.delete("/inspections/<int:inspection_id>")
def delete_inspection(inspection_id: int):
    inspection = Inspection.query.get(inspection_id)
    if inspection is None:
        return jsonify({"error": "Inspection introuvable."}), 404
    db.session.delete(inspection)  # cascade : items + photos
    db.session.commit()
    return "", 204


# ---------------------------------------------------------------------------
# Points de contrôle
# ---------------------------------------------------------------------------

@bp.put("/inspections/<int:inspection_id>/items/<int:item_id>")
def update_item(inspection_id: int, item_id: int):
    item = InspectionItem.query.filter_by(id=item_id, inspection_id=inspection_id).first()
    if item is None:
        return jsonify({"error": "Point de contrôle introuvable pour cette inspection."}), 404
    data = request.get_json(silent=True) or {}
    if "status" in data:
        if data["status"] not in ITEM_STATUSES:
            return jsonify({"error": "Statut invalide : choisir parmi " + ", ".join(ITEM_STATUSES) + "."}), 400
        item.status = data["status"]
    if "comment" in data:
        item.comment = (data.get("comment") or "").strip() or None
    db.session.commit()
    return jsonify({
        "id": item.id,
        "status": item.status,
        "comment": item.comment,
        "photos": [{"id": p.id, "url": f"/api/uploads/{p.filename}"} for p in item.photos],
    })


@bp.post("/inspections/<int:inspection_id>/items/<int:item_id>/photo")
def upload_photo(inspection_id: int, item_id: int):
    item = InspectionItem.query.filter_by(id=item_id, inspection_id=inspection_id).first()
    if item is None:
        return jsonify({"error": "Point de contrôle introuvable pour cette inspection."}), 404
    file = request.files.get("photo")
    if file is None or file.filename == "":
        return jsonify({"error": "Aucun fichier photo reçu (champ « photo » attendu)."}), 400
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_PHOTO_EXTENSIONS:
        return jsonify({"error": "Format de photo non autorisé (jpg, png, gif, webp)."}), 400

    from models import InspectionPhoto
    filename = secure_filename(f"insp{inspection_id}_item{item_id}_{uuid.uuid4().hex[:8]}{ext}")
    file.save(os.path.join(db.app.config["UPLOAD_DIR"], filename))
    photo = InspectionPhoto(item_id=item.id, filename=filename)
    db.session.add(photo)
    db.session.commit()
    return jsonify({"id": photo.id, "url": f"/api/uploads/{photo.filename}"}), 201


@bp.get("/uploads/<path:filename>")
def serve_upload(filename: str):
    return send_from_directory(db.app.config["UPLOAD_DIR"], filename)


# ---------------------------------------------------------------------------
# Rapport / bilan final
# ---------------------------------------------------------------------------

@bp.get("/inspections/<int:inspection_id>/report")
def report(inspection_id: int):
    inspection = Inspection.query.get(inspection_id)
    if inspection is None:
        return jsonify({"error": "Inspection introuvable."}), 404

    counts = {s: 0 for s in ITEM_STATUSES}
    for item in inspection.items:
        counts[item.status] += 1
    total = len(inspection.items)
    checked = total - counts["non_verifie"] - counts["non_applicable"]

    # Indicateur global d'état — simple aide à la décision, SANS valeur de
    # certification mécanique (disclaimer renvoyé dans la réponse).
    if total == 0 or checked < total * 0.5:
        indicator = "insuffisant"
        indicator_label = "Contrôle insuffisant"
    elif counts["probleme"] > 0:
        indicator = "risque"
        indicator_label = "Problèmes détectés"
    elif counts["a_surveiller"] > 0:
        indicator = "vigilance"
        indicator_label = "Points à surveiller"
    else:
        indicator = "bon"
        indicator_label = "Rien de signalé"

    problems = [i for i in inspection.items if i.status == "probleme"]
    watched = [i for i in inspection.items if i.status == "a_surveiller"]
    unverified = [i for i in inspection.items if i.status == "non_verifie"]

    def short(i: InspectionItem) -> dict:
        return {"category": i.category, "label": i.label, "comment": i.comment}

    return jsonify({
        "inspection": serialize_summary(inspection),
        "counts": counts,
        "total_items": total,
        "indicator": indicator,
        "indicator_label": indicator_label,
        "problems": [short(i) for i in problems],
        "watched": [short(i) for i in watched],
        "unverified": [short(i) for i in unverified],
        "disclaimer": "Cet indicateur reflète uniquement les contrôles réalisés par "
                      "l'utilisateur lors de sa visite. TakeCare ne certifie pas l'état "
                      "mécanique du véhicule et ne garantit pas qu'il est sans défaut.",
    })
