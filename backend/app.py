"""TakeCare — Application web d'aide à l'achat de véhicules d'occasion.

Point d'entrée du backend : crée l'application Flask, initialise la base
SQLite, enregistre les routes de l'API REST et sert le frontend.

Lancement :
    cd backend && python app.py
    → API : http://localhost:5000/api/health
    → Interface : http://localhost:5000/
"""

import os

from dotenv import dotenv_values, load_dotenv
from flask import Flask, send_from_directory
from flask_cors import CORS

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
FRONTEND_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "frontend"))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")

load_dotenv(os.path.join(BASE_DIR, ".env"))  # .env propre au backend uniquement


def create_app(test_config: dict | None = None) -> Flask:
    """Application factory : permet aux tests de créer une instance isolée."""
    app = Flask(__name__, static_folder=None)

    # --- Configuration de la base de données -------------------------------
    if test_config:
        app.config.update(test_config)
    else:
        # Configuration lue uniquement dans backend/.env (jamais dans l'OS)
        env_values = dotenv_values(os.path.join(BASE_DIR, ".env"))
        db_url = env_values.get("DATABASE_URL") or \
            f"sqlite:///{os.path.join(BASE_DIR, 'database', 'app.db')}"
        app.config["SQLALCHEMY_DATABASE_URI"] = db_url
        app.config["FLASK_PORT"] = int(env_values.get("FLASK_PORT") or 5000)
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["JSON_AS_ASCII"] = False  # accents lisibles dans les réponses JSON
    app.config["UPLOAD_DIR"] = UPLOAD_DIR
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    # --- Base de données et modèles -----------------------------------------
    from models import db, ensure_db_initialized  # noqa: E402 (import après création app)
    from routes import register_all_blueprints  # noqa: E402

    db.init_app(app)
    if not test_config:
        ensure_db_initialized(app)  # crée les tables si absentes
    register_all_blueprints(app)

    CORS(app)  # le frontend (HTML/JS) appelle l'API depuis un autre emplacement

    # --- Service du frontend (fichiers statiques) ---------------------------
    @app.route("/")
    def index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.route("/<path:path>")
    def static_files(path: str):
        return send_from_directory(FRONTEND_DIR, path)

    @app.errorhandler(404)
    def not_found(_error):
        return {"error": "Ressource introuvable"}, 404

    return app


if __name__ == "__main__":
    application = create_app()
    port = application.config.get("FLASK_PORT", 5000)
    application.run(host="0.0.0.0", port=port, debug=True)
