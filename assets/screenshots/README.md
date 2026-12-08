# Captures d'écran de TakeCare

Ce dossier accueille les captures d'écran de l'application. La liste exacte
des fichiers attendus (par exemple pour la soutenance) :

| Fichier attendu | Contenu | Vue |
|---|---|---|
| `dashboard.png` | Tableau de bord : logo, statistiques, « Comment ça marche ? » | Accueil |
| `recherche.png` | Formulaire d'annonce rempli + bandeau de correspondance | Recherche |
| `checklist.png` | Checklist en cours : barre de progression, statuts cochés, commentaires | Inspection |
| `points_specifiques.png` | Points spécifiques au modèle (défaut signalé, point de vigilance) | Inspection |
| `rapport.png` | Bilan final : indicateur, problèmes détectés, points à surveiller | Inspection |
| `base_vehicules.png` | Arborescence marques → modèles → motorisations → problèmes connus | Base véhicules |
| `mobile.png` | Rendu responsive sur écran de téléphone (≈ 390 px de large) | Toutes |

## Comment générer une capture

1. Lancer l'application :
   ```bash
   cd backend && python database/seed.py && python app.py
   ```
2. Ouvrir http://localhost:5000 dans le navigateur.
3. Naviguer vers la page à capturer, puis faire une capture d'écran
   (touche *Impr. écran* ou outil de capture).
4. Enregistrer l'image dans ce dossier avec le nom indiqué dans le tableau
   ci-dessus (ex. : `dashboard.png`).

Les captures peuvent ensuite être glissées-déposées directement dans
l'éditeur GitHub (bouton « Add files via upload » sur la page du dossier),
puis illustrer le README ou une Issue.
