"""Modèles SQLAlchemy de TakeCare.

Schéma relationnel :

    brands 1 ── N models 1 ── N vehicles 1 ── N known_issues
                                        └── N inspections 1 ── N inspection_items 1 ── N inspection_photos

- Un modèle (voiture) appartient à une marque et couvre une période de production.
- Un véhicule est une variante concrète (motorisation, boîte, puissance).
- Un problème connu est rattaché à un véhicule précis (moteur/boîte) ou à un
  modèle entier si la motorisation n'est pas déterminante.
- Une inspection conserve une « photo » des informations de l'annonce
  (champs snapshot) : elle reste lisible même si le véhicule est supprimé
  de la base de connaissances.
"""

from datetime import datetime, timezone

from flask import Flask
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

SEVERITIES = ("faible", "moyen", "élevé")
ITEM_STATUSES = ("conforme", "a_surveiller", "probleme", "non_verifie", "non_applicable")
ISSUE_STATUSES = (
    "defaut_documente",      # panne documentée par le constructeur / campagnes de rappel
    "defaut_possible",       # signalé par des retours propriétaires, non systématique
    "point_vigilance",       # simple point de contrôle préventif
)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Brand(db.Model):
    """Marque automobile (ex. Volkswagen)."""
    __tablename__ = "brands"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False, index=True)

    models = db.relationship("CarModel", back_populates="brand", cascade="all, delete-orphan")


class CarModel(db.Model):
    """Modèle + génération d'une marque (ex. Golf 7, 2012–2020).

    Nom technique « CarModel » pour éviter la collision avec la variable
    ``models`` du package SQLAlchemy.
    """
    __tablename__ = "models"

    id = db.Column(db.Integer, primary_key=True)
    brand_id = db.Column(db.Integer, db.ForeignKey("brands.id"), nullable=False, index=True)
    name = db.Column(db.String(80), nullable=False, index=True)
    generation = db.Column(db.String(80))
    year_start = db.Column(db.Integer)
    year_end = db.Column(db.Integer)

    brand = db.relationship("Brand", back_populates="models")
    vehicles = db.relationship("Vehicle", back_populates="car_model", cascade="all, delete-orphan")
    issues = db.relationship("KnownIssue", back_populates="car_model", cascade="all, delete-orphan")


class Vehicle(db.Model):
    """Variante concrète : motorisation, code moteur, carburant, boîte, puissance."""
    __tablename__ = "vehicles"

    id = db.Column(db.Integer, primary_key=True)
    model_id = db.Column(db.Integer, db.ForeignKey("models.id"), nullable=False, index=True)
    engine_name = db.Column(db.String(80), nullable=False)   # ex. « 2.0 TDI 150 »
    engine_code = db.Column(db.String(40))                   # ex. « EA288 / CRUA »
    fuel = db.Column(db.String(30))                          # essence | diesel | hybride | électrique
    power_hp = db.Column(db.Integer)
    gearbox = db.Column(db.String(40))                       # manuelle | automatique | DSG…

    car_model = db.relationship("CarModel", back_populates="vehicles")
    issues = db.relationship("KnownIssue", back_populates="vehicle", cascade="all, delete-orphan")
    inspections = db.relationship("Inspection", back_populates="vehicle")


class KnownIssue(db.Model):
    """Problème connu d'un véhicule ou d'un modèle.

    Champ ``status`` : distingue ce qui est documenté (rappel constructeur),
    ce qui est signalé (non systématique) et les simples points de vigilance.
    """
    __tablename__ = "known_issues"

    id = db.Column(db.Integer, primary_key=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey("vehicles.id"), nullable=True, index=True)
    model_id = db.Column(db.Integer, db.ForeignKey("models.id"), nullable=True, index=True)

    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(40), nullable=False)      # moteur, boîte, électronique…
    symptoms = db.Column(db.Text)
    check_points = db.Column(db.Text)
    consequences = db.Column(db.Text)
    severity = db.Column(db.String(10), nullable=False, default="moyen")  # faible | moyen | élevé
    frequency = db.Column(db.String(200))                    # fréquence si source fiable
    repair_cost = db.Column(db.String(80))                   # estimation, si donnée fiable
    status = db.Column(db.String(30), nullable=False, default="defaut_possible")
    source = db.Column(db.String(300))                       # référence à vérifier

    vehicle = db.relationship("Vehicle", back_populates="issues")
    car_model = db.relationship("CarModel", back_populates="issues")


class Inspection(db.Model):
    """Une inspection réalisée par l'utilisateur (snapshot des infos annonce)."""
    __tablename__ = "inspections"

    id = db.Column(db.Integer, primary_key=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey("vehicles.id"), nullable=True)

    # Snapshot de l'annonce (indépendant de la base de connaissances)
    brand_name = db.Column(db.String(80), nullable=False)
    model_name = db.Column(db.String(80), nullable=False)
    generation = db.Column(db.String(80))
    year = db.Column(db.Integer)
    engine_name = db.Column(db.String(80))
    fuel = db.Column(db.String(30))
    gearbox = db.Column(db.String(40))
    power_hp = db.Column(db.Integer)
    mileage_km = db.Column(db.Integer)
    price_eur = db.Column(db.Integer)

    status = db.Column(db.String(20), nullable=False, default="en_cours")  # en_cours | terminee
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    vehicle = db.relationship("Vehicle", back_populates="inspections")
    items = db.relationship("InspectionItem", back_populates="inspection",
                            cascade="all, delete-orphan", order_by="InspectionItem.id")


class InspectionItem(db.Model):
    """Résultat d'un point de contrôle d'une inspection."""
    __tablename__ = "inspection_items"

    id = db.Column(db.Integer, primary_key=True)
    inspection_id = db.Column(db.Integer, db.ForeignKey("inspections.id"), nullable=False, index=True)
    category = db.Column(db.String(60), nullable=False)
    label = db.Column(db.String(200), nullable=False)
    help_text = db.Column(db.Text)
    status = db.Column(db.String(20), nullable=False, default="non_verifie")
    comment = db.Column(db.Text)

    inspection = db.relationship("Inspection", back_populates="items")
    photos = db.relationship("InspectionPhoto", back_populates="item",
                             cascade="all, delete-orphan")


class InspectionPhoto(db.Model):
    """Photo associée à un point de contrôle (fichier stocké dans backend/uploads)."""
    __tablename__ = "inspection_photos"

    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(db.Integer, db.ForeignKey("inspection_items.id"), nullable=False, index=True)
    filename = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    item = db.relationship("InspectionItem", back_populates="photos")


# ---------------------------------------------------------------------------
# Initialisation
# ---------------------------------------------------------------------------

def ensure_db_initialized(app: Flask) -> None:
    """Crée les tables au premier démarrage (persistance SQLite sur disque)."""
    with app.app_context():
        db.create_all()
