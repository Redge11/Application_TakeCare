"""Tests pytest de l'API TakeCare.

Lancement (depuis backend/) :
    python -m pytest tests/ -v

Chaque test utilise une base SQLite temporaire isolée ; le test
« test_persistence » vérifie explicitement que les données survivent à
l'arrêt et au redémarrage de l'application (Objectif 2 du cahier des charges).
"""

import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app  # noqa: E402
from models import db  # noqa: E402
from database.seed import seed  # noqa: E402


@pytest.fixture()
def client():
    """Application de test avec une base SQLite temporaire neuve + données démo."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    app = create_app(test_config={"SQLALCHEMY_DATABASE_URI": f"sqlite:///{path}",
                                  "TESTING": True})
    with app.app_context():
        db.create_all()
    seed(app=app)
    with app.test_client() as client:
        yield client, path
    os.remove(path)


def test_health(client):
    client, _ = client
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.get_json()["status"] == "ok"


def test_seed_data_loaded(client):
    client, _ = client
    brands = client.get("/api/brands").get_json()
    assert len(brands) >= 5
    assert "Volkswagen" in [b["name"] for b in brands]


# ---------------------------------------------------------------------------
# CRUD marques / modèles / véhicules
# ---------------------------------------------------------------------------

def test_brand_crud(client):
    client, _ = client
    # Create
    res = client.post("/api/brands", json={"name": "Toyota"})
    assert res.status_code == 201
    brand_id = res.get_json()["id"]
    # Read
    assert client.get(f"/api/brands/{brand_id}").status_code in (200, 404)  # GET unitaire non exposé
    brands = client.get("/api/brands").get_json()
    assert "Toyota" in [b["name"] for b in brands]
    # Update
    res = client.put(f"/api/brands/{brand_id}", json={"name": "Toyota Motor"})
    assert res.status_code == 200
    assert res.get_json()["name"] == "Toyota Motor"
    # Delete
    assert client.delete(f"/api/brands/{brand_id}").status_code == 204
    assert client.delete(f"/api/brands/{brand_id}").status_code == 404


def test_brand_delete_blocked_with_models(client):
    client, _ = client
    brands = client.get("/api/brands").get_json()
    vw_id = [b for b in brands if b["name"] == "Volkswagen"][0]["id"]
    res = client.delete(f"/api/brands/{vw_id}")
    assert res.status_code == 409
    assert "modèle" in res.get_json()["error"]


def test_brand_duplicate_rejected(client):
    client, _ = client
    res = client.post("/api/brands", json={"name": "Peugeot"})
    assert res.status_code == 409


def test_model_and_vehicle_crud(client):
    client, _ = client
    brands = client.get("/api/brands").get_json()
    bmw_id = [b for b in brands if b["name"] == "BMW"][0]["id"]
    # Create model
    res = client.post("/api/models", json={"brand_id": bmw_id, "name": "Série 3 G20",
                                           "year_start": 2019, "year_end": 2025})
    assert res.status_code == 201
    model_id = res.get_json()["id"]
    # Create vehicle
    res = client.post("/api/vehicles", json={"model_id": model_id, "engine_name": "320d 190",
                                             "fuel": "diesel", "power_hp": 190, "gearbox": "automatique"})
    assert res.status_code == 201
    vehicle_id = res.get_json()["id"]
    # Update
    res = client.put(f"/api/vehicles/{vehicle_id}", json={"power_hp": 190})
    assert res.status_code == 200
    # Invalid year rejected
    res = client.post("/api/models", json={"brand_id": bmw_id, "name": "X", "year_start": 1000})
    assert res.status_code == 400


def test_validation_errors(client):
    client, _ = client
    assert client.post("/api/brands", json={}).status_code == 400
    assert client.post("/api/brands", json={"name": ""}).status_code == 400
    assert client.get("/api/vehicles/999999/issues").status_code == 404
    assert client.get("/api/inspections/999999").status_code == 404


# ---------------------------------------------------------------------------
# Recherche + problèmes connus
# ---------------------------------------------------------------------------

def test_search_exact_match_with_issues(client):
    client, _ = client
    res = client.post("/api/search", json={
        "brand_name": "Peugeot", "model_name": "208",
        "engine_name": "1.2 PureTech", "gearbox": "Manuelle"})
    assert res.status_code == 200
    data = res.get_json()
    assert data["match"] == "exact"
    labels = [p["label"] for p in data["checklist"]]
    # La checklist doit contenir les points spécifiques issus des problèmes connus
    assert any("PureTech" in l for l in labels)
    assert any("État extérieur" == p["category"] for p in data["checklist"])


def test_search_unknown_model_falls_back(client):
    client, _ = client
    res = client.post("/api/search", json={"brand_name": "Toyota", "model_name": "Corolla",
                                           "engine_name": "1.6 Valvematic"})
    data = res.get_json()
    assert data["match"] == "none"
    assert data["checklist"]  # checklist de base universelle fournie


def test_vehicle_issues_endpoint(client):
    client, _ = client
    vehicles = client.get("/api/vehicles").get_json()
    golf_tdi = [v for v in vehicles if v["engine_name"] == "2.0 TDI 150"][0]
    issues = client.get(f"/api/vehicles/{golf_tdi['id']}/issues").get_json()
    assert issues
    assert all(set({"name", "description", "category", "severity", "status", "source"}) <= set(i) for i in issues)


# ---------------------------------------------------------------------------
# Cycle de vie d'une inspection
# ---------------------------------------------------------------------------

def test_inspection_full_lifecycle(client):
    client, _ = client
    search = client.post("/api/search", json={
        "brand_name": "Volkswagen", "model_name": "Golf 7",
        "engine_name": "2.0 TDI", "gearbox": "Manuelle"}).get_json()

    # Create avec snapshot de l'annonce
    res = client.post("/api/inspections", json={
        "vehicle_id": search["vehicle"]["id"],
        "mileage_km": 145000, "price_eur": 10500, "year": 2015})
    assert res.status_code == 201
    inspection = res.get_json()
    iid = inspection["id"]
    assert inspection["brand_name"] == "Volkswagen"
    assert inspection["total_items"] > 30
    assert all(i["status"] == "non_verifie" for i in inspection["items"])

    # Update items : statuts + commentaires
    items = inspection["items"]
    res = client.put(f"/api/inspections/{iid}/items/{items[0]['id']}",
                     json={"status": "probleme", "comment": "Bosse aile avant droite"})
    assert res.get_json()["status"] == "probleme"
    # La moitié des points doit être contrôlée pour un indicateur exploitable
    client.put(f"/api/inspections/{iid}/items/{items[1]['id']}", json={"status": "conforme"})
    client.put(f"/api/inspections/{iid}/items/{items[2]['id']}", json={"status": "a_surveiller"})
    half = int(len(items) / 2) + 1  # > 50 % des points contrôlés
    for item in items[3:half]:
        client.put(f"/api/inspections/{iid}/items/{item['id']}", json={"status": "conforme"})

    # Statut invalide refusé
    res = client.put(f"/api/inspections/{iid}/items/{items[3]['id']}", json={"status": "peut-être"})
    assert res.status_code == 400

    # Rapport / bilan
    report = client.get(f"/api/inspections/{iid}/report").get_json()
    assert report["counts"]["probleme"] == 1
    assert report["indicator"] == "risque"
    assert report["disclaimer"]
    assert len(report["problems"]) == 1
    assert report["problems"][0]["comment"] == "Bosse aile avant droite"

    # Terminer, lister, modifier, supprimer
    assert client.put(f"/api/inspections/{iid}", json={"status": "terminee"}).status_code == 200
    listings = client.get("/api/inspections").get_json()
    assert any(i["id"] == iid and i["status"] == "terminee" for i in listings)
    assert client.delete(f"/api/inspections/{iid}").status_code == 204
    assert client.get(f"/api/inspections/{iid}").status_code == 404


def test_inspection_from_unknown_vehicle_uses_base_checklist(client):
    client, _ = client
    res = client.post("/api/inspections", json={
        "brand_name": "Dacia", "model_name": "Sandero", "mileage_km": 80000})
    assert res.status_code == 201
    data = res.get_json()
    assert data["brand_name"] == "Dacia"
    assert data["total_items"] > 25


# ---------------------------------------------------------------------------
# Persistance (Objectif 2 du cahier des charges)
# ---------------------------------------------------------------------------

def test_persistence_after_restart(client):
    """Arrête l'application, en crée une nouvelle sur le MÊME fichier SQLite :
    les données doivent être toujours présentes."""
    client, path = client
    search = client.post("/api/search", json={
        "brand_name": "Renault", "model_name": "Clio 4", "engine_name": "1.5 dCi"}).get_json()
    inspection = client.post("/api/inspections", json={
        "vehicle_id": search["vehicle"]["id"], "mileage_km": 95000}).get_json()
    del client  # « arrêt » de l'application

    # Redémarrage sur le même fichier de base
    app2 = create_app(test_config={"SQLALCHEMY_DATABASE_URI": f"sqlite:///{path}"})
    with app2.test_client() as c2:
        brands = c2.get("/api/brands").get_json()
        assert "Renault" in [b["name"] for b in brands]
        fetched = c2.get(f"/api/inspections/{inspection['id']}")
        assert fetched.status_code == 200
        assert fetched.get_json()["mileage_km"] == 95000
