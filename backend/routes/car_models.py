"""CRUD des modèles / générations : /api/models."""

from flask import Blueprint, jsonify, request

from models import Brand, CarModel, db
from services.validators import ValidationError, as_int, clamp_year, require

bp = Blueprint("car_models", __name__)


def serialize(m: CarModel) -> dict:
    return {
        "id": m.id,
        "brand_id": m.brand_id,
        "brand_name": m.brand.name,
        "name": m.name,
        "generation": m.generation,
        "year_start": m.year_start,
        "year_end": m.year_end,
        "vehicles_count": len(m.vehicles),
    }


@bp.get("/models")
def list_models():
    brand_id = request.args.get("brand_id", type=int)
    query = CarModel.query
    if brand_id:
        query = query.filter_by(brand_id=brand_id)
    models = query.order_by(CarModel.name).all()
    return jsonify([serialize(m) for m in models])


@bp.post("/models")
def create_model():
    data = request.get_json(silent=True) or {}
    try:
        require(data, "brand_id", "name")
        brand_id = as_int(data["brand_id"], "brand_id")
        payload = {"name": data["name"].strip(), "brand_id": brand_id}
        if data.get("generation"):
            payload["generation"] = data["generation"].strip()
        if data.get("year_start"):
            payload["year_start"] = clamp_year(data["year_start"], "year_start")
        if data.get("year_end"):
            payload["year_end"] = clamp_year(data["year_end"], "year_end")
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    if Brand.query.get(brand_id) is None:
        return jsonify({"error": "Marque introuvable."}), 404
    model = CarModel(**payload)
    db.session.add(model)
    db.session.commit()
    return jsonify(serialize(model)), 201


@bp.put("/models/<int:model_id>")
def update_model(model_id: int):
    model = CarModel.query.get(model_id)
    if model is None:
        return jsonify({"error": "Modèle introuvable."}), 404
    data = request.get_json(silent=True) or {}
    try:
        if "name" in data and data["name"]:
            model.name = data["name"].strip()
        if "generation" in data:
            model.generation = (data.get("generation") or "").strip() or None
        if data.get("year_start"):
            model.year_start = clamp_year(data["year_start"], "year_start")
        if data.get("year_end"):
            model.year_end = clamp_year(data["year_end"], "year_end")
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    db.session.commit()
    return jsonify(serialize(model))


@bp.delete("/models/<int:model_id>")
def delete_model(model_id: int):
    """Refusé si le modèle possède des véhicules ou des problèmes connus."""
    model = CarModel.query.get(model_id)
    if model is None:
        return jsonify({"error": "Modèle introuvable."}), 404
    if model.vehicles:
        return jsonify({
            "error": "Impossible de supprimer ce modèle : il possède encore "
                     f"{len(model.vehicles)} véhicule(s) / motorisation(s). Supprimez-les d'abord.",
        }), 409
    db.session.delete(model)
    db.session.commit()
    return "", 204
