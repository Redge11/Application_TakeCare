"""Initialisation de la base de données TakeCare avec des données de démonstration.

IMPORTANT — politique de données :
- Les « problèmes connus » ci-dessous sont des défauts réels et largement
  documentés (campagnes de rappel constructeurs, presse automobile), mais ils
  ne sont JAMAIS systématiques sur tous les exemplaires. Chaque fiche porte
  un champ `status` (defaut_documente / defaut_possible / point_vigilance)
  et un champ `source` à vérifier.
- Les coûts de réparation sont des ORDRES DE GRANDEUR à vérifier auprès
  d'un professionnel.
- La base ne prétend pas recenser tous les véhicules du marché : elle est
  conçue pour être enrichie progressivement via l'API (POST /api/brands,
  /api/models, /api/vehicles, /api/known-issues).

Usage :
    cd backend && python database/seed.py [--reset]
    (avec --reset la base existante est supprimée avant remplissage)
"""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app  # noqa: E402
from models import (  # noqa: E402
    Brand, CarModel, KnownIssue, Vehicle, db,
)

DEMO_DATA = [
    {
        "brand": "Volkswagen",
        "model": {
            "name": "Golf 7", "generation": "Mk7 (Type 5G)", "year_start": 2012, "year_end": 2020,
            "vehicles": [
                {"engine_name": "1.6 TDI 105", "engine_code": "EA288 / CXXB", "fuel": "diesel", "power_hp": 105, "gearbox": "manuelle"},
                {"engine_name": "2.0 TDI 150", "engine_code": "EA288 / CRUA", "fuel": "diesel", "power_hp": 150, "gearbox": "manuelle"},
                {"engine_name": "1.4 TSI 125", "engine_code": "EA211 / CZCA", "fuel": "essence", "power_hp": 125, "gearbox": "manuelle"},
                {"engine_name": "1.4 TSI 125", "engine_code": "EA211 / CZCA", "fuel": "essence", "power_hp": 125, "gearbox": "DSG 7 (DQ200)"},
            ],
            "issues": [
                {
                    "scope": "model", "category": "moteur", "severity": "moyen", "status": "defaut_possible",
                    "name": "Encrassement de la vanne EGR et de l'admission (TDI)",
                    "description": "Sur les motorisations TDI à usage essentiellement urbain, la vanne EGR et le collecteur d'admission peuvent s'encrasser (calamine), provoquant des pertes de puissance et un voyant moteur. Défaut signalé mais non systématique : il dépend fortement du type d'usage.",
                    "symptoms": "Voyant moteur allumé, pertes de puissance en mode dégradé, fumée noire à l'accélération.",
                    "check_points": "Demander les factures de nettoyage EGR/admission ; au démarrage à froid, observer la fumée ; vérifier l'absence de mode dégradé pendant l'essai.",
                    "consequences": "Mode dégradé, contre-visite au contrôle technique si voyant allumé.",
                    "frequency": "Signalé fréquemment sur les exemplaires à fort usage urbain — chiffre précis non publié.",
                    "repair_cost": "≈ 300 à 600 € (nettoyage/replace vanne EGR) — ordre de grandeur à vérifier.",
                    "source": "Retours propriétaires et presse automobile — à vérifier (donnée de démonstration).",
                },
                {
                    "scope": "vehicle_index", "vehicle_index": 3, "category": "boîte de vitesses", "severity": "élevé", "status": "defaut_documente",
                    "name": "Boîte DSG 7 DQ200 : embrayage et mécatronique",
                    "description": "La boîte robotisée DQ200 à embrayage sec a fait l'objet de campagnes de rappel (logiciel + mécatronique). Des patinages, à-coups et pannes de mécatronique ont été documentés par le constructeur, surtout sur les premiers millésimes.",
                    "symptoms": "À-coups au démarrage en côte, patinage, tremblement à basse vitesse, voyant clignotant de la boîte.",
                    "check_points": "Essai en côte et manœuvres à basse vitesse ; demander la preuve des campagnes de rappel effectuées ; vérifier la vidange de la mécatronique.",
                    "consequences": "Remplacement d'embrayages ou de la mécatronique : immobilisation et coût élevé hors garantie.",
                    "frequency": "Défaillances documentées par campagnes de rappel constructeur (notamment 2013-2014) — non systématique.",
                    "repair_cost": "≈ 1 500 à 3 000 € (embrayage/mécatronique) — ordre de grandeur à vérifier.",
                    "source": "Campagnes de rappel Volkswagen DQ200 (rappel constructeur) — à vérifier sur le site officiel RCA de VW.",
                },
                {
                    "scope": "model", "category": "divers", "severity": "faible", "status": "point_vigilance",
                    "name": "Courroie de distribution (EA211 / EA288) selon préconisations",
                    "description": "Point de vigilance général : vérifier que le remplacement de la courroie de distribution (et de la pompe à eau) a bien été effectué selon le plan d'entretien du constructeur, sinon le remplacer.",
                    "symptoms": "Sans symptôme fiable avant rupture : c'est un contrôle documentaire et préventif.",
                    "check_points": "Exiger le carnet d'entretien et la facture de remplacement de la courroie.",
                    "consequences": "Rupture de courroie = moteur généralement irréparable économiquement.",
                    "repair_cost": "≈ 500 à 900 € chez un professionnel — ordre de grandeur à vérifier.",
                    "source": "Plans d'entretien constructeur Volkswagen — à vérifier selon millésime et motorisation.",
                },
            ],
        },
    },
    {
        "brand": "Renault",
        "model": {
            "name": "Clio 4", "generation": "Phase 1/2 (X98)", "year_start": 2012, "year_end": 2019,
            "vehicles": [
                {"engine_name": "1.5 dCi 90", "engine_code": "K9K", "fuel": "diesel", "power_hp": 90, "gearbox": "manuelle"},
                {"engine_name": "0.9 TCe 90", "engine_code": "H4Bt", "fuel": "essence", "power_hp": 90, "gearbox": "manuelle"},
            ],
            "issues": [
                {
                    "scope": "vehicle_index", "vehicle_index": 0, "category": "moteur", "severity": "moyen", "status": "defaut_possible",
                    "name": "1.5 dCi (K9K) : vanne EGR et turbo encrassés en usage urbain",
                    "description": "Le 4-cylindres diesel K9K est réputé robuste, mais en usage urbain la vanne EGR et le turbo peuvent s'encrasser. Défaut signalé par les propriétaires, non systématique.",
                    "symptoms": "Pertes de puissance, voyant moteur, fumée noire, sifflement du turbo.",
                    "check_points": "Essai autoroute (reprises à haut régime) ; contrôler l'absence de jeu/bruit du turbo ; historique de nettoyage EGR.",
                    "consequences": "Remplacement turbo/EGR, mode dégradé.",
                    "repair_cost": "≈ 400 à 1 200 € selon pièce — ordre de grandeur à vérifier.",
                    "source": "Retours propriétaires et presse automobile — à vérifier (donnée de démonstration).",
                },
                {
                    "scope": "vehicle_index", "vehicle_index": 1, "category": "moteur", "severity": "moyen", "status": "defaut_possible",
                    "name": "0.9 TCe 90 : consommation d'huile signalée sur certains exemplaires",
                    "description": "Des propriétaires signalent une surconsommation d'huile sur le 3-cylindres TCe 90 (H4Bt) sur certains exemplaires. Défaut possible, non systématique : à contrôler avant achat.",
                    "symptoms": "Niveau d'huile bas entre deux vidanges, fumée bleue à l'échappement.",
                    "check_points": "Vérifier le niveau et l'état de l'huile moteur ; demander l'historique des compléments d'huile ; surveiller la fumée à l'accélération.",
                    "consequences": "Compléments d'huile réguliers ; dans les cas extrêmes, révision moteur.",
                    "frequency": "Signalé par des retours propriétaires — chiffre précis non publié.",
                    "repair_cost": "Variable : de 0 € (surveillance) à plusieurs milliers d'€ (révision moteur) — à vérifier.",
                    "source": "Retours propriétaires (forums) — à vérifier (donnée de démonstration).",
                },
            ],
        },
    },
    {
        "brand": "Peugeot",
        "model": {
            "name": "208", "generation": "Phase 1/2 (A9)", "year_start": 2012, "year_end": 2019,
            "vehicles": [
                {"engine_name": "1.2 PureTech 82", "engine_code": "EB2", "fuel": "essence", "power_hp": 82, "gearbox": "manuelle"},
                {"engine_name": "1.2 PureTech 110", "engine_code": "EB2ADT", "fuel": "essence", "power_hp": 110, "gearbox": "manuelle"},
                {"engine_name": "1.6 BlueHDi 100", "engine_code": "DV6", "fuel": "diesel", "power_hp": 100, "gearbox": "manuelle"},
            ],
            "issues": [
                {
                    "scope": "model", "category": "moteur", "severity": "élevé", "status": "defaut_documente",
                    "name": "1.2 PureTech : courroie de distribution humide qui se désagrège",
                    "description": "Sur les moteurs PureTech à courroie humide (baignant dans l'huile), des dégradations prématurées de la courroie ont été documentées : les fragments peuvent obstruer la pompe à huile et provoquer une casse moteur. Le constructeur a organisé des rappels et prolongé la garantie sur certains millésimes. Vérifier systématiquement les campagnes effectuées.",
                    "symptoms": "Voyant pression d'huile, bruit de claquement, particules noires dans l'huile vidangée, mode dégradé.",
                    "check_points": "Demander la preuve du remplacement de la courroie ou des campagnes de rappel ; vidange récente avec huile conforme ; écouter le moteur à froid.",
                    "consequences": "Pompe à huile bouchée → casse moteur possible.",
                    "frequency": "Défaillances documentées par campagnes de rappel Stellantis (2021-2022) — tous les exemplaires ne sont pas affectés.",
                    "repair_cost": "≈ 1 000 à 1 500 € (courroie + pompe à huile) — souvent pris en charge via campagne — à vérifier.",
                    "source": "Campagnes de rappel constructeur Stellantis pour moteurs PureTech — à vérifier sur le site officiel Stellantis / PSA.",
                },
            ],
        },
    },
    {
        "brand": "Ford",
        "model": {
            "name": "Fiesta", "generation": "Mk7/Mk8 (JA8)", "year_start": 2008, "year_end": 2023,
            "vehicles": [
                {"engine_name": "1.0 EcoBoost 100", "engine_code": "Fox 1.0", "fuel": "essence", "power_hp": 100, "gearbox": "manuelle"},
                {"engine_name": "1.25 Duratec 82", "engine_code": "Sigma", "fuel": "essence", "power_hp": 82, "gearbox": "manuelle"},
            ],
            "issues": [
                {
                    "scope": "vehicle_index", "vehicle_index": 0, "category": "moteur", "severity": "élevé", "status": "defaut_documente",
                    "name": "1.0 EcoBoost : courroie humide + problème d'étanchéité du circuit de refroidissement",
                    "description": "Le 3-cylindres EcoBoost utilise une courroie de distribution humide (dans l'huile) sensible à la dégradation prématurée, et les premières versions ont fait l'objet de rappels liés à des pertes de liquide de refroidissement pouvant entraîner une surchauffe et une casse moteur. Vérifier les campagnes effectuées et l'historique du remplacement de la courroie humide.",
                    "symptoms": "Claquements à froid, perte de liquide de refroidissement, voyant moteur, surchauffe.",
                    "check_points": "Contrôler le niveau de liquide de refroidissement et son état ; demander les preuves de rappel constructeur ; vérifier l'historique de remplacement de la courroie humide.",
                    "consequences": "Casse moteur en cas de surchauffe non traitée.",
                    "frequency": "Documenté par campagnes de rappel Ford — non systématique.",
                    "repair_cost": "≈ 1 000 à 1 800 € (courroie) ; casse moteur bien plus — à vérifier.",
                    "source": "Campagnes de rappel Ford EcoBoost — à vérifier sur le site officiel Ford.",
                },
            ],
        },
    },
    {
        "brand": "BMW",
        "model": {
            "name": "Série 1", "generation": "F20/F21", "year_start": 2011, "year_end": 2019,
            "vehicles": [
                {"engine_name": "116d 116", "engine_code": "N47D20 / B37", "fuel": "diesel", "power_hp": 116, "gearbox": "manuelle"},
                {"engine_name": "118i 136", "engine_code": "N13B16", "fuel": "essence", "power_hp": 136, "gearbox": "manuelle"},
            ],
            "issues": [
                {
                    "scope": "model", "category": "moteur", "severity": "élevé", "status": "defaut_documente",
                    "name": "Diesel N47 : chaîne de distribution en fin de vie prématurée",
                    "description": "Le moteur diesel N47D20 (utilisé jusqu'au début des années 2010) a connu des défaillances prématurées de la chaîne de distribution (située côté volant moteur, remplacée donc coûteuse en main-d'œuvre). Les millésimes plus récents utilisent le B37/B47 qui a corrigé ce défaut. Sur un exemplaire récent, c'est un défaut possible plutôt que systématique.",
                    "symptoms": "Claquement métallique à l'arrière du moteur au démarrage à froid, voyant moteur.",
                    "check_points": "Écouter le démarrage à froid ; demander les factures de remplacement de chaîne si kilométrage élevé ; privilégier les exemplaires postérieurs au passage au B37.",
                    "consequences": "Rupture de chaîne → casse moteur.",
                    "repair_cost": "≈ 2 000 à 3 500 € (remplacement chaîne) — ordre de grandeur à vérifier.",
                    "source": "Défaillances N47 largement documentées par la presse automobile — à vérifier selon millésime exact.",
                },
            ],
        },
    },
]


def seed(reset: bool = False, app=None) -> None:
    app = app or create_app()
    with app.app_context():
        db_path = app.config["SQLALCHEMY_DATABASE_URI"].replace("sqlite:///", "")
        if reset and db_path and os.path.exists(db_path):
            os.remove(db_path)
            print(f"Base supprimée : {db_path}")
        db.create_all()
        if Brand.query.first() is not None:
            print("La base contient déjà des données — rien à faire (utiliser --reset pour tout recharger).")
            return

        for entry in DEMO_DATA:
            brand = Brand(name=entry["brand"])
            db.session.add(brand)
            db.session.flush()
            m = entry["model"]
            model = CarModel(brand_id=brand.id, name=m["name"], generation=m["generation"],
                             year_start=m["year_start"], year_end=m["year_end"])
            db.session.add(model)
            db.session.flush()
            vehicles = []
            for v in m["vehicles"]:
                vehicle = Vehicle(model_id=model.id, engine_name=v["engine_name"],
                                  engine_code=v["engine_code"], fuel=v["fuel"],
                                  power_hp=v["power_hp"], gearbox=v["gearbox"])
                db.session.add(vehicle)
                vehicles.append(vehicle)
            db.session.flush()
            for issue in m["issues"]:
                kwargs = {k: v for k, v in issue.items()
                          if k not in ("scope", "vehicle_index")}
                if issue.get("scope") == "vehicle_index":
                    kwargs["vehicle_id"] = vehicles[issue["vehicle_index"]].id
                else:
                    kwargs["model_id"] = model.id
                db.session.add(KnownIssue(**kwargs))
        db.session.commit()
        print(f"Base de démonstration créée : {Brand.query.count()} marques, "
              f"{CarModel.query.count()} modèles, {Vehicle.query.count()} véhicules, "
              f"{KnownIssue.query.count()} problèmes connus documentés.")


if __name__ == "__main__":
    seed(reset="--reset" in sys.argv)
