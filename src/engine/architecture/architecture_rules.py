"""Règles de choix architectural. Propriétaire : Membre 2."""

from src.core.schemas import ArchitectureStyle, ProjectRequirements


def choose_style(requirements: ProjectRequirements) -> ArchitectureStyle:
    raise NotImplementedError
