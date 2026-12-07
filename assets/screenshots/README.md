# Captures d'écran de TakeCare

Ce dossier accueille les captures d'écran de l'application (tableau de bord,
base véhicules, checklist d'inspection, rapport final).

## Comment générer une capture

1. Lancer l'application :
   ```bash
   cd backend && python database/seed.py && python app.py
   ```
2. Ouvrir http://localhost:5000 dans le navigateur.
3. Naviguer vers la page à capturer, puis faire une capture d'écran
   (touche *Impr. écran* ou outil de capture).
4. Enregistrer l'image dans ce dossier, par exemple :
   - `dashboard.png` — tableau de bord ;
   - `base_vehicules.png` — base de données automobile ;
   - `inspection.png` — checklist d'inspection en cours ;
   - `rapport.png` — bilan final imprimable.

Les captures peuvent ensuite être glissées-déposées directement dans
l'éditeur GitHub pour illustrer le README ou une Issue.
