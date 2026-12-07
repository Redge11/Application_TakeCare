"""Routes de l'API REST de TakeCare.

Toutes les routes sont préfixées par /api. Le frontend appelle exactement
ses adresses (contrat Front↔Back défini en début de projet) :

    GET    /api/health
    GET    /api/stats
    GET    /api/catalog               (données de la base automobile, compactes)
    CRUD   /api/brands, /api/models, /api/vehicles, /api/known-issues
    GET    /api/vehicles/<id>/issues
    POST   /api/search                (recherche d'un véhicule d'annonce)
    CRUD   /api/inspections (+ /api/inspections/<id>/items/<item_id> et photo)
"""

from flask import Blueprint, jsonify

from models import db
from .brands import bp as brands_bp
from .car_models import bp as models_bp
from .vehicles import bp as vehicles_bp
from .known_issues import bp as issues_bp
from .inspections import bp as inspections_bp

health_bp = Blueprint("health", __name__)


@health_bp.get("/health")
def health():
    return {"status": "ok", "app": "TakeCare", "api_version": "1.0"}


@health_bp.get("/stats")
def stats():
    """Statistiques simples affichées sur le tableau de bord."""
    from models import Inspection, InspectionItem, Vehicle, CarModel, Brand
    from sqlalchemy import func

    total_items = InspectionItem.query.count()
    detected = InspectionItem.query.filter_by(status="probleme").count()
    watched = InspectionItem.query.filter_by(status="a_surveiller").count()
    return {
        "inspections": Inspection.query.count(),
        "inspections_terminees": Inspection.query.filter_by(status="terminee").count(),
        "vehicules_conus": Vehicle.query.count(),
        "modeles_conus": CarModel.query.count(),
        "marques_conues": Brand.query.count(),
        "points_verifies": total_items,
        "problemes_detectes": detected,
        "points_a_surveiller": watched,
    }


@health_bp.get("/catalog")
def catalog():
    """Arborescence marques → modèles → véhicules pour le frontend."""
    from models import Brand

    brands = Brand.query.order_by(Brand.name).all()
    return jsonify([
        {
            "id": b.id,
            "name": b.name,
            "models": [
                {
                    "id": m.id,
                    "name": m.name,
                    "generation": m.generation,
                    "year_start": m.year_start,
                    "year_end": m.year_end,
                    "vehicles": [
                        {
                            "id": v.id,
                            "engine_name": v.engine_name,
                            "engine_code": v.engine_code,
                            "fuel": v.fuel,
                            "power_hp": v.power_hp,
                            "gearbox": v.gearbox,
                        } for v in m.vehicles
                    ],
                } for m in b.models
            ],
        } for b in brands
    ])


def register_all_blueprints(app):
    app.register_blueprint(health_bp, url_prefix="/api")
    app.register_blueprint(brands_bp, url_prefix="/api")
    app.register_blueprint(models_bp, url_prefix="/api")
    app.register_blueprint(vehicles_bp, url_prefix="/api")
    app.register_blueprint(issues_bp, url_prefix="/api")
    app.register_blueprint(inspections_bp, url_prefix="/api")
    _ = db  # garde l'import pour les blueprints
