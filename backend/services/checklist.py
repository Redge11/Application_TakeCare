"""Génération de la checklist d'inspection personnalisée.

Deux sources de points de contrôle :
1. La checklist de base (6 catégories), identique pour tous les véhicules.
2. Les problèmes connus du véhicule / du modèle, qui deviennent des points
   spécifiques dans la catégorie « Points spécifiques au modèle ».
"""

BASE_CHECKLIST = [
    ("État extérieur", [
        ("Carrosserie : rayures, bosses, traces de réparation",
         "Vérifier l'homogénéité des teintes et les écarts d'alignement entre éléments."),
        ("Peinture : zones repeintes ou écart de teinte",
         "Un capot ou un pare-chocs plus brillant peut indiquer une réparation après choc."),
        ("Alignement des éléments ( portes, capot, coffre )",
         "Des interstices inégaux peuvent révéler un accident."),
        ("Traces de corrosion ( ailes bas, bas de caisse, passages de roue )",
         "Inspecter également sous les baguettes et autour des vitres."),
        ("État des vitrages : impacts, fissures, micro-bulles de composite",
         "Un impact dans le champ de vision du conducteur peut rendre le contrôle technique refusable."),
        ("État des pneus : usure, DOT, épreuve légère",
         "Vérifier que les 4 pneus ont la même marque/dimensions et que le DOT n'est pas trop ancien."),
    ]),
    ("Habitacle", [
        ("État des sièges ( usure, fonctionnement des réglages )",
         "Une usure incohérente avec le kilométrage affiché est un signal d'alerte."),
        ("Usure du volant, des pédales et du pommeau",
         "Comparer avec le kilométrage : commande peu cohérente → doute sur le compteur."),
        ("Fonctionnement des équipements : radio, écran, aide au parking",
         "Tester chaque bouton, chaque fonction connue du modèle."),
        ("Climatisation : air froid, absence d'odeur",
         "Une odeur de moisi peut indiquer un filtre d'habitacle saturé ou une fuite."),
        ("Vitres électriques et toit ouvrant",
         "Monter/descendre chaque vitre complètement."),
        ("Voyants du tableau de bord au démarrage",
         "Tous les voyants doivent s'allumer puis s'éteindre ; un voyant moteur ou ABS fixe est un alerte."),
    ]),
    ("Mécanique", [
        ("Démarrage à froid ( moteur et bruits )",
         "Idéalement assister au premier démarrage de la journée : c'est là que se révèlent beaucoup de défauts."),
        ("Bruits anormaux ( claquements, sifflements, grincements )",
         "Faire tourner le moteur au ralenti capot ouvert."),
        ("Fuites moteur : huile, liquide de refroidissement",
         "Inspecter les joints de culasse, le carter et le sol sous la voiture."),
        ("État des fluides ( huile, refroidissement, frein )",
         "Huile « mayonnaise » (blanchâtre) = possible infiltration de liquide de refroidissement."),
        ("Fumées à l'échappement ( couleur, odeur )",
         "Bleue = huile, blanche persistante = joint de culasse, noire = mélange trop riche."),
        ("Vibrations et fonctionnement de la transmission",
         "Tester l'embrayage / la boîte au point mort et à l'arrêt."),
    ]),
    ("Essai routier", [
        ("Comportement du moteur ( accélération, reprises )",
         "Tester sur plusieurs plages de régime, y compris à froid puis chaud."),
        ("Passage des rapports ( fluidité, craquements )",
         "Sur boîte automatique/robotisée : vérifier l'absence de à-coups ou de patinage."),
        ("Freinage : efficacité, absence de vibration, tirage",
         "Un volant qui vibre au freinage peut signaler des disques voilés."),
        ("Direction : précision, jeu, centrage",
         "La voiture doit garder sa trajectoire en lâchant brièvement le volant sur une route droite."),
        ("Suspensions : bruits sur bosses, tenue de route",
         "Des cliquetis sur ralentisseur peuvent indiquer des silentblocs ou amortisseurs fatigués."),
        ("Bruits anormaux à vitesse ( roulements, transmission )",
         "Un sifflement qui augmente avec la vitesse évoque un roulement de roue."),
    ]),
    ("Vérifications administratives", [
        ("Carte grise : propriétaire, mentions, cohérence VIN/plaque",
         "Le nom du vendeur doit figurer sur la carte grise (ou procuré signé)."),
        ("Contrôle technique : valide, moins de 6 mois, défauts majeurs mentionnés",
         "Exiger le rapport détaillé du CT et comparer les défauts avec l'état réel."),
        ("Historique d'entretien : carnet rempli, tampons, régularité",
         "Vérifier les grandes révisions (distribution, courroie) selon le plan du constructeur."),
        ("Factures de réparation récentes",
         "Elles confirment l'entretien et permettent de contacter le garage."),
        ("Nombre de propriétaires précédents",
         "Beaucoup de propriétaires en peu d'années = usage intensif ou défaut caché."),
        ("Certificat de situation administrative (non-gage, non-VE)",
         "À demander au vendeur : la vente est impossible si le véhicule est gagé."),
        ("Cohérence du kilométrage ( carnet, CT successifs, historique )",
         "Comparer les kilométrages relevés sur les anciens contrôles techniques."),
    ]),
]

CATEGORY_FOR_ISSUE = {
    "moteur": "Points spécifiques au modèle",
    "boîte de vitesses": "Points spécifiques au modèle",
    "électronique": "Points spécifiques au modèle",
    "transmission": "Points spécifiques au modèle",
    "suspension": "Points spécifiques au modèle",
    "freinage": "Points spécifiques au modèle",
    "carrosserie": "Points spécifiques au modèle",
    "divers": "Points spécifiques au modèle",
}

STATUS_LABELS = {
    "defaut_documente": ("⚠ Défaut documenté", "Problème documenté par le constructeur ou une campagne de rappel — non systématique sur tous les exemplaires."),
    "defaut_possible": ("⚑ Défaut signalé", "Signalé par des retours de propriétaires — à vérifier, n'affecte pas tous les exemplaires."),
    "point_vigilance": ("🔍 Point de vigilance", "Simple point de contrôle préventif recommandé."),
}


def build_base_items() -> list[dict]:
    """Retourne la checklist de base sous forme de dictionnaires prêts pour l'API."""
    items = []
    for category, points in BASE_CHECKLIST:
        for label, help_text in points:
            items.append({
                "category": category,
                "label": label,
                "help_text": help_text,
            })
    return items


def build_specific_items(issues: list) -> list[dict]:
    """Transforme les problèmes connus en points de contrôle personnalisés."""
    items = []
    for issue in issues:
        badge, explanation = STATUS_LABELS.get(issue.status, ("Défaut signalé", ""))
        label = f"{badge} — {issue.name}"
        help_lines = [f"Catégorie : {issue.category}."]
        if issue.symptoms:
            help_lines.append(f"Symptômes observables : {issue.symptoms}")
        if issue.check_points:
            help_lines.append(f"Points à vérifier : {issue.check_points}")
        if issue.consequences:
            help_lines.append(f"Conséquences possibles : {issue.consequences}")
        if issue.repair_cost:
            help_lines.append(f"Coût estimatif de réparation : {issue.repair_cost}")
        help_lines.append(explanation)
        if issue.source:
            help_lines.append(f"Source à vérifier : {issue.source}")
        items.append({
            "category": CATEGORY_FOR_ISSUE.get(issue.category, "Points spécifiques au modèle"),
            "label": label,
            "help_text": " ".join(help_lines),
            "severity": issue.severity,
        })
    return items
