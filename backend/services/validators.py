"""Petits utilitaires de validation et de sérialisation pour l'API."""


class ValidationError(ValueError):
    """Erreur de validation des données reçues par l'API (→ HTTP 400)."""


def require(data: dict, *fields: str) -> None:
    """Vérifie que chaque champ obligatoire est présent et non vide."""
    if not isinstance(data, dict):
        raise ValidationError("Corps de requête JSON attendu.")
    missing = [f for f in fields if data.get(f) in (None, "")]
    if missing:
        raise ValidationError(f"Champ(s) obligatoire(s) manquant(s) : {', '.join(missing)}")


def as_int(value, field: str) -> int:
    """Convertit en entier, avec message clair si la valeur est invalide."""
    try:
        return int(value)
    except (TypeError, ValueError):
        raise ValidationError(f"Le champ « {field} » doit être un nombre entier.")


def clamp_year(value, field: str) -> int:
    year = as_int(value, field)
    if year < 1950 or year > 2100:
        raise ValidationError(f"Le champ « {field} » doit être une année plausible (1950–2100).")
    return year
