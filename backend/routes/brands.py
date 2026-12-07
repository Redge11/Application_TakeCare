"""CRUD des marques : /api/brands."""

from flask import Blueprint, jsonify, request

from models import Brand, db
from services.validators import ValidationError, require

bp = Blueprint("brands", __name__)


@bp.get("/brands")
def list_brands():
    brands = Brand.query.order_by(Brand.name).all()
    return jsonify([{"id": b.id, "name": b.name, "models_count": len(b.models)} for b in brands])


@bp.post("/brands")
def create_brand():
    data = request.get_json(silent=True) or {}
    try:
        require(data, "name")
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400

    name = data["name"].strip()
    if Brand.query.filter_by(name=name).first():
        return jsonify({"error": f"La marque « {name} » existe déjà."}), 409
    brand = Brand(name=name)
    db.session.add(brand)
    db.session.commit()
    return jsonify({"id": brand.id, "name": brand.name, "models_count": 0}), 201


@bp.put("/brands/<int:brand_id>")
def update_brand(brand_id: int):
    brand = Brand.query.get(brand_id)
    if brand is None:
        return jsonify({"error": "Marque introuvable."}), 404
    data = request.get_json(silent=True) or {}
    try:
        require(data, "name")
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    name = data["name"].strip()
    existing = Brand.query.filter(Brand.name == name, Brand.id != brand_id).first()
    if existing:
        return jsonify({"error": f"La marque « {name} » existe déjà."}), 409
    brand.name = name
    db.session.commit()
    return jsonify({"id": brand.id, "name": brand.name})


@bp.delete("/brands/<int:brand_id>")
def delete_brand(brand_id: int):
    """Suppression cohérente : refusée si la marque possède des modèles."""
    brand = Brand.query.get(brand_id)
    if brand is None:
        return jsonify({"error": "Marque introuvable."}), 404
    if brand.models:
        return jsonify({
            "error": "Impossible de supprimer cette marque : elle possède encore "
                     f"{len(brand.models)} modèle(s). Supprimez d'abord ses modèles.",
        }), 409
    db.session.delete(brand)
    db.session.commit()
    return "", 204
