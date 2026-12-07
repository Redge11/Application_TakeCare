"""CRUD des problèmes connus : /api/known-issues."""

from flask import Blueprint, jsonify, request

from models import CarModel, KnownIssue, SEVERITIES, Vehicle, db
from services.validators import ValidationError, as_int, require

bp = Blueprint("known_issues", __name__)

VALID_CATEGORIES = (
    "moteur", "boîte de vitesses", "électronique", "transmission",
    "suspension", "freinage", "carrosserie", "divers",
)
VALID_STATUSES = ("defaut_documente", "defaut_possible", "point_vigilance")


def serialize(i: KnownIssue) -> dict:
    return {
        "id": i.id,
        "vehicle_id": i.vehicle_id,
        "model_id": i.model_id,
        "scope": ("vehicule" if i.vehicle_id else "modele") if (i.vehicle_id or i.model_id) else "aucun",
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
    }


def _check_targets(data: dict) -> str | None:
    """Retourne un message d'erreur si vehicle_id/model_id sont incohérents."""
    vehicle_id = data.get("vehicle_id")
    model_id = data.get("model_id")
    if vehicle_id in (None, "") and model_id in (None, ""):
        return "Un problème doit être rattaché à un véhicule (vehicle_id) ou à un modèle (model_id)."
    if vehicle_id not in (None, ""):
        if Vehicle.query.get(as_int(vehicle_id, "vehicle_id")) is None:
            return "Véhicule introuvable."
        v = Vehicle.query.get(as_int(vehicle_id, "vehicle_id"))
        if data.get("model_id") not in (None, "") and v.car_model.id != as_int(data["model_id"], "model_id"):
            return "Incohérence : le véhicule n'appartient pas à ce modèle."
    elif CarModel.query.get(as_int(model_id, "model_id")) is None:
        return "Modèle introuvable."
    return None


@bp.get("/known-issues")
def list_issues():
    vehicle_id = request.args.get("vehicle_id", type=int)
    model_id = request.args.get("model_id", type=int)
    query = KnownIssue.query
    if vehicle_id:
        query = query.filter_by(vehicle_id=vehicle_id)
    if model_id:
        query = query.filter_by(model_id=model_id)
    return jsonify([serialize(i) for i in query.all()])


@bp.post("/known-issues")
def create_issue():
    data = request.get_json(silent=True) or {}
    try:
        require(data, "name", "description", "category")
        severity = data.get("severity") or "moyen"
        status = data.get("status") or "defaut_possible"
        if severity not in SEVERITIES:
            return jsonify({"error": f"Gravité invalide : choisir parmi {', '.join(SEVERITIES)}."}), 400
        if status not in VALID_STATUSES:
            return jsonify({"error": f"Statut invalide : choisir parmi {', '.join(VALID_STATUSES)}."}), 400
        if data["category"] not in VALID_CATEGORIES:
            return jsonify({"error": f"Catégorie invalide : choisir parmi {', '.join(VALID_CATEGORIES)}."}), 400
        error = _check_targets(data)
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    if error:
        return jsonify({"error": error}), 400

    issue = KnownIssue(
        vehicle_id=as_int(data["vehicle_id"], "vehicle_id") if data.get("vehicle_id") not in (None, "") else None,
        model_id=as_int(data["model_id"], "model_id") if data.get("model_id") not in (None, "") else None,
        name=data["name"].strip(),
        description=data["description"].strip(),
        category=data["category"],
        symptoms=(data.get("symptoms") or "").strip() or None,
        check_points=(data.get("check_points") or "").strip() or None,
        consequences=(data.get("consequences") or "").strip() or None,
        severity=severity,
        frequency=(data.get("frequency") or "").strip() or None,
        repair_cost=(data.get("repair_cost") or "").strip() or None,
        status=status,
        source=(data.get("source") or "").strip() or None,
    )
    db.session.add(issue)
    db.session.commit()
    return jsonify(serialize(issue)), 201


@bp.put("/known-issues/<int:issue_id>")
def update_issue(issue_id: int):
    issue = KnownIssue.query.get(issue_id)
    if issue is None:
        return jsonify({"error": "Problème connu introuvable."}), 404
    data = request.get_json(silent=True) or {}
    try:
        if data.get("severity"):
            if data["severity"] not in SEVERITIES:
                return jsonify({"error": "Gravité invalide."}), 400
            issue.severity = data["severity"]
        if data.get("status"):
            if data["status"] not in VALID_STATUSES:
                return jsonify({"error": "Statut invalide."}), 400
            issue.status = data["status"]
        if data.get("category"):
            if data["category"] not in VALID_CATEGORIES:
                return jsonify({"error": "Catégorie invalide."}), 400
            issue.category = data["category"]
        for field in ("name", "description", "symptoms", "check_points",
                      "consequences", "frequency", "repair_cost", "source"):
            if field in data:
                setattr(issue, field, (data.get(field) or "").strip() or None)
        error = _check_targets(data) if ("vehicle_id" in data or "model_id" in data) else None
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    if error:
        return jsonify({"error": error}), 400
    db.session.commit()
    return jsonify(serialize(issue))


@bp.delete("/known-issues/<int:issue_id>")
def delete_issue(issue_id: int):
    issue = KnownIssue.query.get(issue_id)
    if issue is None:
        return jsonify({"error": "Problème connu introuvable."}), 404
    db.session.delete(issue)
    db.session.commit()
    return "", 204
