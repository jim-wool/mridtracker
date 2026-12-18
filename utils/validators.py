from __future__ import annotations

import re
from datetime import date

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def validate_email(email: str) -> str:
    cleaned = (email or "").strip().lower()
    if not EMAIL_RE.match(cleaned):
        raise ValueError("Adresse e-mail invalide.")
    return cleaned


def validate_password(password: str) -> str:
    if not password or len(password) < 8:
        raise ValueError("Le mot de passe doit contenir au moins 8 caractères.")
    return password


def validate_pain_score(score: int) -> int:
    if not isinstance(score, int) or isinstance(score, bool) or not (0 <= score <= 10):
        raise ValueError("Le score de douleur doit être un entier entre 0 et 10.")
    return score


def validate_progress(progress: int | None) -> int | None:
    if progress is None:
        return None
    if not isinstance(progress, int) or isinstance(progress, bool) or not (0 <= progress <= 100):
        raise ValueError("La progression doit être un entier entre 0 et 100.")
    return progress


def validate_date_range(start: date, end: date | None) -> None:
    if end is not None and end < start:
        raise ValueError("La date de fin ne peut pas être antérieure à la date de début.")
