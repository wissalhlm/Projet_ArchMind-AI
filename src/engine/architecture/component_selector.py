"""Sélection des composants et relations. Propriétaire : Membre 2."""

from src.core.schemas import ArchitectureComponent, ComponentRelationship, ProjectRequirements


def select_components(requirements: ProjectRequirements) -> list[ArchitectureComponent]:
    raise NotImplementedError


def define_relationships(components: list[ArchitectureComponent]) -> list[ComponentRelationship]:
    raise NotImplementedError
