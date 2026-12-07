"""CRUD des véhicules (variantes / motorisations) : /api/vehicles.

Inclut :
- GET /api/vehicles/<id>/issues  → problèmes connus d'un véhicule (au sens
  large : rattachés au véhicule ou à son modèle).
- POST /api/search               → recherche type « annonce » : retourne la
  variante reconnue dans la base et sa checklist personnalisée.
"""

from flask import Blueprint, jsonify, request
from sqlalchemy import func, or_

from models import CarModel, KnownIssue, Vehicle, db
from services.checklist import build_base_items, build_specific_items
from services.validators import ValidationError, as_int, require

bp = Blueprint("vehicles", __name__)


def serialize(v: Vehicle) -> dict:
    return {
        "id": v.id,
        "model_id": v.model_id,
        "brand_name": v.car_model.brand.name,
        "model_name": v.car_model.name,
        "generation": v.car_model.generation,
        "year_start": v.car_model.year_start,
        "year_end": v.car_model.year_end,
        "engine_name": v.engine_name,
        "engine_code": v.engine_code,
        "fuel": v.fuel,
        "power_hp": v.power_hp,
        "gearbox": v.gearbox,
    }


def vehicle_issues(vehicle: Vehicle) -> list[KnownIssue]:
    """Problèmes rattachés au véhicule précis OU à son modèle entier."""
    return (KnownIssue.query
            .filter(or_(KnownIssue.vehicle_id == vehicle.id,
                        KnownIssue.model_id == vehicle.model_id))
            .all())


@bp.get("/vehicles")
def list_vehicles():
    model_id = request.args.get("model_id", type=int)
    query = Vehicle.query
    if model_id:
        query = query.filter_by(model_id=model_id)
    return jsonify([serialize(v) for v in query.order_by(Vehicle.engine_name).all()])


@bp.get("/vehicles/<int:vehicle_id>/issues")
def get_vehicle_issues(vehicle_id: int):
    vehicle = Vehicle.query.get(vehicle_id)
    if vehicle is None:
        return jsonify({"error": "Véhicule introuvable."}), 404

    def serialize_issue(i: KnownIssue) -> dict:
        return {
            "id": i.id,
            "name": i.name,
            "description": i.description,
            "category": i.category,
            "symptoms": i.symptoms,
            "check_points": i.check_points,
            "consequences": i.consequences,
            "severity": i.severity,
            "frequency": i.frequency,
            "repair_cost": i.repair_cost,
            "status": i.status,
            "source": i.source,
            "scope": "vehicule" if i.vehicle_id == vehicle.id else "modele",
        }

    issues = sorted(vehicle_issues(vehicle),
                    key=lambda i: ({"élevé": 0, "moyen": 1, "faible": 2}.get(i.severity, 3)))
    return jsonify([serialize_issue(i) for i in issues])


@bp.post("/vehicles")
def create_vehicle():
    data = request.get_json(silent=True) or {}
    try:
        require(data, "model_id", "engine_name")
        model_id = as_int(data["model_id"], "model_id")
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    model = CarModel.query.get(model_id)
    if model is None:
        return jsonify({"error": "Modèle introuvable."}), 404

    vehicle = Vehicle(
        model_id=model_id,
        engine_name=data["engine_name"].strip(),
        engine_code=(data.get("engine_code") or "").strip() or None,
        fuel=(data.get("fuel") or "").strip() or None,
        power_hp=as_int(data["power_hp"], "power_hp") if data.get("power_hp") not in (None, "") else None,
        gearbox=(data.get("gearbox") or "").strip() or None,
    )
    db.session.add(vehicle)
    db.session.commit()
    return jsonify(serialize(vehicle)), 201


@bp.put("/vehicles/<int:vehicle_id>")
def update_vehicle(vehicle_id: int):
    vehicle = Vehicle.query.get(vehicle_id)
    if vehicle is None:
        return jsonify({"error": "Véhicule introuvable."}), 404
    data = request.get_json(silent=True) or {}
    try:
        if data.get("model_id"):
            model = CarModel.query.get(as_int(data["model_id"], "model_id"))
            if model is None:
                return jsonify({"error": "Modèle introuvable."}), 404
            vehicle.model_id = model.id
        if data.get("engine_name"):
            vehicle.engine_name = data["engine_name"].strip()
        for field in ("engine_code", "fuel", "gearbox"):
            if field in data:
                setattr(vehicle, field, (data.get(field) or "").strip() or None)
        if "power_hp" in data:
            vehicle.power_hp = as_int(data["power_hp"], "power_hp") if data.get("power_hp") not in (None, "") else None
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    db.session.commit()
    return jsonify(serialize(vehicle))


@bp.delete("/vehicles/<int:vehicle_id>")
def delete_vehicle(vehicle_id: int):
    """Le véhicule est supprimé avec ses problèmes connus ; les inspections
    existantes restent consultables grâce aux champs « snapshot »."""
    vehicle = Vehicle.query.get(vehicle_id)
    if vehicle is None:
        return jsonify({"error": "Véhicule introuvable."}), 404
    db.session.delete(vehicle)
    db.session.commit()
    return "", 204


@bp.post("/search")
def search_vehicle():
    """Recherche depuis le formulaire « annonce ».

    Essaye de retrouver la variante exacte dans la base. Si aucune
    correspondance exacte n'existe, retourne les variantes proches de la base
    (même marque / modèle) et une checklist de base générique, pour ne jamais
    présenter une base incomplète comme exhaustive.
    """
    data = request.get_json(silent=True) or {}
    try:
        require(data, "brand_name", "model_name")
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    brand_name = data["brand_name"].strip().lower()
    model_name = data["model_name"].strip().lower()
    engine = (data.get("engine_name") or "").strip().lower()
    gearbox = (data.get("gearbox") or "").strip().lower()

    candidates = (Vehicle.query.join(CarModel)
                  .filter(func.lower(CarModel.name) == model_name)
                  .all())
    candidates = [v for v in candidates if v.car_model.brand.name.lower() == brand_name]

    exact, close = [], []
    for v in candidates:
        score = 0
        if engine and engine in v.engine_name.lower():
            score += 2
        if gearbox and gearbox in (v.gearbox or "").lower():
            score += 1
        if score >= 2:
            exact.append(v)
        elif score > 0:
            close.append(v)

    checklist = build_base_items()
    if exact:
        match = exact[0]
        checklist += build_specific_items(vehicle_issues(match))
        return jsonify({
            "match": "exact",
            "vehicle": serialize(match),
            "checklist": checklist,
        })
    if close:
        return jsonify({
            "match": "close",
            "vehicle": serialize(close[0]),
            "alternatives": [serialize(v) for v in close],
            "checklist": checklist,
        })
    return jsonify({
        "match": "none",
        "message": "Aucune variante exacte dans la base pour cette annonce. "
                   "La checklist de base (universelle) a été générée ; la base "
                   "de données peut être enrichie par l'équipe.",
        "checklist": checklist,
    })
