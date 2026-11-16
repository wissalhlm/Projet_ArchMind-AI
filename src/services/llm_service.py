"""Appels à Gemini API (retry limité, erreurs). Propriétaire : Membre 1."""

from config import settings


def generate_json(prompt: str, schema: dict | None = None) -> dict:
    """Appelle Gemini et renvoie un dict JSON validable."""
    raise NotImplementedError
