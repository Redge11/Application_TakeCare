<p align="center">
  <img src="assets/logo.svg" alt="Logo TakeCare" width="140">
</p>

<h1 align="center">TakeCare</h1>

<p align="center"><b>Assistant web d'inspection de véhicules d'occasion</b><br>
Une checklist personnalisée pour préparer l'achat d'un véhicule d'occasion.</p>

---

## 1. Présentation du projet

**TakeCare** est une application web développée dans le cadre d'une étude de cas
pratique de **Méthodologie DevOps** (travail en binôme sur GitHub avec
l'assistance de l'IA). Elle accompagne les particuliers lors de l'achat d'un
véhicule d'occasion : l'utilisateur saisit les informations de l'annonce qu'il
a repérée (par exemple une Volkswagen Golf 7 de 2015, 2.0 TDI, 145 000 km,
10 500 €), et TakeCare génère une **checklist d'inspection personnalisée**
à partir de sa base de données automobile : problèmes mécaniques connus de la
motorisation, défauts électroniques récurrents, points de vigilance selon la
boîte de vitesses, opérations d'entretien à vérifier, documents administratifs
à demander au vendeur et points de contrôle pendant l'essai routier.

Pendant la visite, l'utilisateur coche chaque point (*conforme*, *à
surveiller*, *problème détecté*, *non vérifié*, *non applicable*), peut ajouter
un commentaire et une photo, puis obtient un **bilan final** imprimable.

> ⚠️ **Avertissement important** : les « problèmes connus » stockés dans la
> base sont des défauts réels et documentés (campagnes de rappel constructeurs,
> presse automobile), mais ils ne sont **jamais systématiques** sur tous les
> exemplaires. TakeCare ne certifie pas l'état mécanique d'un véhicule et ne
> garantit pas qu'il est sans défaut. La base de démonstration est volontairement
> réduite et conçue pour être enrichie progressivement.

## 2. Identité visuelle

Le logo (ci-dessus, fichier `assets/logo.svg`, décliné en PNG 512×512 pour
l'icône) représente une silhouette de voiture accompagnée d'un médaillon de
contrôle vert : la promesse de l'application — *vérifier avant d'acheter*.
Il apparaît :

- dans l'en-tête de l'interface (`frontend/assets/logo.svg`),
- tout en haut de ce README,
- dans le dossier `assets/` du dépôt.

Palette : bleu nuit `#0F2742`, blanc, gris, avec des accents de vert `#2ECC71`
(état conforme) et d'orange `#F39C12` (points à surveiller).

## 3. Objectifs de l'application

| Objectif pédagogique | Réalisation dans le projet |
|---|---|
| Livrer un produit fonctionnel avec CRUD | CRUD complet sur marques, modèles, véhicules, problèmes connus et inspections |
| Garantir la persistance | Base SQLite sur disque (`backend/database/app.db`) : les données survivent à l'arrêt du serveur |
| Collaborer proprement à deux | Branches `back` et `front`, Pull Requests vers `main`, Issues GitHub |
| Rendre le projet reproductible | README avec commandes exactes, `requirements.txt`, `.env.example` |
| Garder la maîtrise face à l'IA | Chaque fichier est commenté et explicable ; les erreurs de l'IA ont été corrigées (voir §16 et §18) |

## 4. Fonctionnalités disponibles

- **Tableau de bord** : présentation, statistiques (inspections, véhicules en base, problèmes détectés), accès rapide.
- **Recherche de véhicule** : formulaire d'annonce (marque, modèle, année, motorisation, carburant, boîte, kilométrage, prix) alimenté par la base de données. Correspondance exacte, proche ou absence de correspondance (checklist universelle en repli).
- **Checklist d'inspection personnalisée** en 6 catégories : état extérieur, habitacle, mécanique, essai routier, vérifications administratives, **points spécifiques au modèle** (issus des problèmes connus de la base).
- **Statuts par point de contrôle** : conforme / à surveiller / problème détecté / non vérifié / non applicable + commentaire + photo.
- **Base de données automobile** consultable et enrichissable (marques → modèles/générations → motorisations → problèmes connus avec gravité, symptômes, conséquences, coût estimatif et source).
- **Rapport d'inspection** : indicateur global d'état, problèmes détectés, points à surveiller, éléments non vérifiés, disclaimer, **impression / export PDF** via le navigateur.
- **Gestion des inspections** : créer, consulter, terminer, supprimer ; les véhicules déjà inspectés restent consultables (snapshot des annonces).

**Captures d'écran** : les captures de l'application (tableau de bord, recherche
d'annonce, checklist, points spécifiques au modèle, bilan final, base véhicules,
vue mobile) sont regroupées dans [`assets/screenshots/`](assets/screenshots/) —
la liste exacte des fichiers attendus et la procédure de génération sont
décrites dans le [guide des captures](assets/screenshots/README.md).

## 5. Technologies utilisées

| Couche | Choix | Pourquoi |
|---|---|---|
| Backend | **Python 3 + Flask** | Simple, lisible, idéal pour une démonstration |
| ORM | **SQLAlchemy** (via Flask-SQLAlchemy) | Requêtes sécurisées (anti-injection SQL) et relations propres |
| Base de données | **SQLite** | Fichier unique sur disque, aucune installation, persistance garantie |
| API | **REST JSON** | Contrat simple et testable entre front et back |
| Frontend | **HTML / CSS / JavaScript** natifs | Aucun build, aucune dépendance, facile à expliquer |
| Tests | **pytest** | 13 tests couvrant le CRUD, la recherche, le cycle d'inspection et la persistance |

## 6. Architecture du projet

```text
Application_TakeCare/
├── assets/                  # Logo + captures d'écran (Membre B)
│   ├── logo.svg
│   └── screenshots/         # Captures à générer (voir assets/screenshots/README.md)
├── backend/                 # API REST + base de données (Membre A)
│   ├── app.py               # Application factory Flask, service du frontend
│   ├── requirements.txt
│   ├── .env.example         # Exemple de configuration (à copier en .env)
│   ├── database/
│   │   └── seed.py          # Données de démonstration documentées
│   │   └── app.db           # Base SQLite (créée à l'exécution, non versionnée)
│   ├── models/              # Modèles SQLAlchemy (7 tables)
│   ├── routes/              # Blueprints : brands, models, vehicles, known_issues, inspections
│   ├── services/            # Génération de checklist + validation des données
│   ├── uploads/             # Photos ajoutées par les utilisateurs (non versionnées)
│   └── tests/               # Tests pytest
├── frontend/                # Interface web (Membre B)
│   ├── index.html
│   ├── css/style.css
│   ├── js/app.js
│   └── assets/logo.svg
├── .gitignore
└── README.md
```

Le backend sert également les fichiers du frontend (`http://localhost:5000/`)
pour simplifier la démonstration, tout en conservant la **séparation stricte**
des dossiers `/backend` et `/frontend` exigée par le cahier des charges.

## 7. Schéma et explication de la base de données

```text
brands (marques)
  └── 1:N → models (modèles + générations + années de production)
              ├── 1:N → vehicles (motorisations : code moteur, carburant, puissance, boîte)
              │           └── 1:N → known_issues (problèmes connus spécifiques)
              └── 1:N → known_issues (problèmes connus au niveau du modèle)
vehicles 1:N → inspections (une inspection = une visite)
inspections 1:N → inspection_items (résultat de chaque point de contrôle)
inspection_items 1:N → inspection_photos (photos des défauts)
```

Explications :

- **`known_issues`** peut être rattaché soit à un **véhicule précis** (ex. :
  la boîte DSG 7 DQ200), soit à un **modèle entier** (ex. : la courroie humide
  des PureTech) : c'est le champ `vehicle_id` ou `model_id` (l'un des deux).
- **`inspections`** conserve une **copie (snapshot)** des informations de
  l'annonce (marque, modèle, moteur, kilométrage, prix…) : si le véhicule est
  supprimé de la base de connaissances, les inspections passées restent lisibles.
- **Clés étrangères + cascades** : supprimer une marque supprime ses modèles,
  leurs véhicules et leurs problèmes ; en revanche l'API **refuse** (HTTP 409)
  de supprimer une marque qui possède encore des modèles, pour éviter les
  suppressions accidentelles.
- Toutes les requêtes passent par **SQLAlchemy** : aucune chaîne SQL
  concaténée, donc pas d'injection SQL.

Contenu de démonstration inclus : 5 marques, 5 modèles, 13 motorisations,
8 problèmes connus documentés (PureTech 1.2, EcoBoost 1.0, DSG 7 DQ200,
N47 BMW, vanne EGR TDI, TCe 90…), chacun avec gravité, symptômes, points à
vérifier, conséquences, coût estimatif et **source à vérifier**.

## 8. Communication frontend ↔ backend

Le frontend est une page unique (SPA) qui ne contient **aucune donnée en dur** :
toute l'information transite par l'API REST en `fetch()` JSON :

```text
Navigateur (index.html + app.js)
    │  fetch("http://localhost:5000/api/…")
    ▼
Flask (backend/app.py → blueprints dans backend/routes/)
    │  SQLAlchemy (requêtes sécurisées)
    ▼
SQLite (backend/database/app.db)
```

Séquence type d'une inspection :

1. `GET /api/catalog` → remplit les listes déroulantes (marques/modèles/moteurs).
2. `POST /api/search` avec les infos de l'annonce → renvoie la variante reconnue et la checklist.
3. `POST /api/inspections` → crée l'inspection avec ses 30+ points de contrôle.
4. `PUT /api/inspections/1/items/42` à chaque clic sur un statut ou commentaire.
5. `GET /api/inspections/1/report` → bilan final (indicateur, listes, disclaimer).

Le CORS est activé (`flask-cors`) pour permettre le développement avec un
serveur frontend séparé.

## 9. Prérequis d'installation

- **Python 3.9 ou plus** (`python --version`)
- Un navigateur web moderne (Firefox, Chrome, Edge…)
- Aucune base de données à installer : SQLite est intégré à Python.
- Pas d'accès Internet requis au lancement.

## 10. Installation et lancement (commandes exactes)

```bash
# 1. Récupérer le projet
git clone https://github.com/Redge11/Application_TakeCare.git
cd Application_TakeCare

# 2. Créer et activer un environnement virtuel (recommandé)
python -m venv .venv
source .venv/bin/activate        # Linux / macOS
# .venv\Scripts\activate         # Windows

# 3. Installer les dépendances backend
pip install -r backend/requirements.txt

# 4. (optionnel) Configurer l'environnement
cp backend/.env.example backend/.env   # valeurs par défaut convenables

# 5. Charger les données de démonstration (5 marques, 13 véhicules, 8 problèmes connus)
cd backend
python database/seed.py          # ajouter --reset pour recharger à zéro

# 6. Lancer l'application
python app.py
```

Puis ouvrir **http://localhost:5000** dans le navigateur.

- API de santé : http://localhost:5000/api/health → `{"status": "ok"}`
- Tests : `cd backend && python -m pytest tests/ -v`

> La base `backend/database/app.db` est créée automatiquement au premier
> lancement si elle n'existe pas : **les données restent sur disque**, vous
> pouvez arrêter et relancer le serveur sans rien perdre.

## 11. Guide d'utilisation

1. **Accueil** : cliquez sur « Démarrer une inspection ».
2. **Recherche** : choisissez la marque puis le modèle (listes issues de la
   base), complétez motorisation, boîte, année, kilométrage et prix, puis
   « Générer la checklist ». Le bandeau indique si une correspondance exacte
   a été trouvée.
3. « Créer l'inspection » ouvre la **checklist interactive** : pour chaque
   point, choisissez un statut, ajoutez un commentaire et éventuellement une
   photo. La barre de progression se met à jour en direct.
4. « **Terminer & générer le bilan** » affiche le rapport : indicateur global,
   problèmes détectés, points à surveiller, éléments non vérifiés.
5. « Imprimer / Exporter en PDF » utilise la fenêtre d'impression du navigateur
   (choisir « Enregistrer au format PDF »).
6. **Base véhicules** : cliquez sur un véhicule pour afficher ses problèmes
   connus documentés ; le bouton « Ajouter un problème » permet d'enrichir la
   base (statut documenté / signalé / vigilance).
7. **Inspections** : retrouvez toutes vos inspections avec leur progression ;
   ouvrez-en une pour la continuer ou la supprimer.

## 12. Organisation GitHub

Le dépôt suit la méthodologie du cahier des charges :

- **`main`** : version officielle et fonctionnelle — jamais codée directement.
- **`back`** (Membre A — Back & Data) : base de données, modèles, API, tests.
- **`front`** (Membre B — Front, Visuel & Doc) : interface, logo, README, captures.
- Commits réguliers et thématiques (12+ au moment de la livraison), sans
  « big bang commit ».
- Fusions vers `main` via des **Pull Requests** vérifiées : les tests pytest
  sont relancés avant chaque fusion.

## 13. Branches utilisées

| Branche | Contenu | Membre |
|---|---|---|
| `main` | Version stable fusionnée après validation | binôme |
| `back` | `backend/`, `.env.example`, `.gitignore` | Membre A (Back & Data) |
| `front` | `frontend/`, `assets/`, `README.md` | Membre B (Front, Visuel & Doc) |

## 14. Issues et Pull Requests

Quatre Issues organisent le projet (assignées au membre responsable) :

1. **Création de la base de données et des modèles** — schéma relationnel, modèles SQLAlchemy, persistance SQLite.
2. **Développement de l'API backend** — routes CRUD (marques, modèles, véhicules, problèmes connus), recherche, inspections, tests.
3. **Développement de l'interface frontend** — HTML/CSS/JS, logo, dashboard, formulaire de recherche, checklist interactive.
4. **Connexion frontend/backend et documentation** — appels `fetch` vers l'API, rapport final, README complet, captures d'écran.

Pull Requests réalisées (vérifiées et relues avant chaque fusion) :

- **PR #5** : `back` → `main` — backend complet (API + BDD + tests pytest 13/13 relancés), *ferme les issues #1 et #2*.
- **PR #6** : `front` → `main` — frontend complet + logo + documentation, vérifiée par un test manuel de tous les parcours (recherche → checklist → bilan), *ferme les issues #3 et #4*.

## 15. Répartition du travail entre les collaborateurs

| Rôle | Membre GitHub | Missions réalisées |
|---|---|---|
| Membre A — **Back & Data** (branche `back`) | [@K0aalan](https://github.com/K0aalan) | Architecture Flask, schéma relationnel SQLite, modèles SQLAlchemy, routes CRUD de l'API, moteur de checklist, données de démonstration documentées, tests pytest |
| Membre B — **Front, Visuel & Doc** (branche `front`) | [@Majid017](https://github.com/Majid017) | Logo, maquette et interface HTML/CSS responsive, JavaScript de connexion à l'API, checklist interactive et rapport, README, captures d'écran |

> Remarque : [@K0aalan](https://github.com/K0aalan) et [@Majid017](https://github.com/Majid017)
> sont les deux collaborateurs du dépôt. La correspondance rôle ↔ membre
> (backend / frontend) est à confirmer par l'équipe et s'ajuste en une ligne.
> La répartition des dossiers `/backend` vs `/frontend` suit strictement le
> cahier des charges.

## 16. Retour d'expérience sur l'utilisation de l'IA

L'IA (assistant de développement) a été utilisée comme **accélérateur**, pas
comme pilote : l'équipe a imposé l'arborescence, le contrat d'API et la
politique de données (ne jamais inventer un problème automobile), puis relu,
testé et corrigé chaque fichier. Points marquants :

- **Ce qui a bien marché** : génération rapide de la structure des modèles
  SQLAlchemy et des blueprints Flask, rédaction de la checklist de base en 5
  catégories, écriture de la suite de tests pytest.
- **Ce qui a nécessité notre vigilance** : l'IA a produit du code « plausible »
  qui ne tournait pas (voir la correction détaillée au §18) ; nous avons dû
  exécuter chaque route et corriger les erreurs une par une. Nous avons aussi
  rejeté des propositions trop complexes (framework frontend, PostgreSQL,
  authentification) hors périmètre des 4 heures.
- **Politique de données** : aucun problème automobile n'a été inventé. Les
  8 problèmes de démonstration sont des défauts réels et connus (rappels
  constructeurs), mais leur fréquence, leur coût et leur présence sur un
  exemplaire donné **doivent être vérifiés** : c'est indiqué dans chaque fiche
  et dans l'interface.

## 17. Deux exemples de prompts utilisés

**Prompt 1 (structuration du backend) :**
> « Crée le backend Flask de notre application TakeCare en respectant
> l'arborescence imposée : dossier /backend avec app.py, models/, routes/,
> services/, database/. Base SQLite + SQLAlchemy, 7 tables (brands, models,
> vehicles, known_issues, inspections, inspection_items, inspection_photos),
> API REST avec GET/POST/PUT/DELETE sur /api/brands, /api/models,
> /api/vehicles, /api/inspections et GET /api/vehicles/:id/issues. Explique
> chaque fichier généré. »

**Prompt 2 (checklist personnalisée) :**
> « Notre base contient des problèmes connus par véhicule (gravité, symptômes,
> points à vérifier, conséquences, coût, source, statut documenté/signalé/
> vigilance). Génère un service Python qui transforme la checklist universelle
> de base (état extérieur, habitacle, mécanique, essai routier, administratif)
> plus les problèmes connus du véhicule en une checklist d'inspection
> personnalisée renvoyée en JSON pour le frontend. Ne dois JAMAIS présenter un
> défaut comme systématique. »

## 18. Difficulté générée par l'IA et correction apportée

**Erreur rencontrée** : l'IA avait généré les fichiers de routes avec des
**imports relatifs** (`from ..models import db`). Comme les routes sont des
packages de premier niveau (le chemin `backend/` est ajouté à `sys.path`),
l'exécution plantait immédiatement : `ImportError: attempted relative import
beyond top-level package`. Deux autres bugs du même type ont été détectés en
testant l'API : un filtre de recherche sensible à la casse (`"golf 7" ≠
"Golf 7"` sous SQLite) qui faisait échouer toute recherche de Golf, et un
`load_dotenv()` qui remontait jusqu'au `.env` du dossier parent et écrasait
l'URL de la base avec une valeur incompatible.

**Corrections apportées par l'équipe** :

1. Remplacement des imports relatifs par des imports absolus (`from models import …`, `from services import …`) dans tous les fichiers de routes.
2. Recherche insensible à la casse via `func.lower(CarModel.name) == model_name`.
3. Chargement de la configuration **uniquement** depuis `backend/.env` (`dotenv_values(os.path.join(BASE_DIR, ".env"))`), ce qui rend l'application insensible à l'environnement externe.

Leçon retenue : **tester chaque fichier généré par l'IA dès qu'il est écrit**,
plutôt qu'à la fin — chaque correction a été faite en quelques minutes grâce
aux tests pytest.

---

<p align="center"><i>TakeCare — projet pédagogique DevOps. Les données de
démonstration sont documentées mais à vérifier ; l'application ne remplace pas
l'expertise d'un professionnel de l'automobile.</i></p>