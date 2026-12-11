"""Orchestrateur du pipeline : point d'intégration des 3 membres.

app.py ne doit contenir AUCUNE logique métier : il appelle ces fonctions.

    analyze  : description -> ProjectRequirements (LLM + garde-fous + second avis ML)   Membre 1
    design   : architecture, composants, comparaison, validation                          Membres 2 et 3
    render   : diagrammes C4, UML Component, UML Sequence                                 Membres 2 et 3
"""
import logging
import re
import unicodedata

from src.core.schemas import ArchitectureModel, ProjectRequirements

log = logging.getLogger(__name__)

_SEQUENCE_WORDS = {
    "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5,
    "six": 6, "sept": 7, "huit": 8, "neuf": 9, "dix": 10, "plusieurs": 3,
}
_SEQUENCE_RE = re.compile(
    r"(\d+|" + "|".join(_SEQUENCE_WORDS) + r")\b"
    r"(?:\s+[\w'’-]+){0,6}?\s+"
    r"(?:séquences?|sequences?)\b"
)


def extract_sequence_count(text: str) -> int:
    """Nombre de diagrammes de séquence demandés (« 3 diagrammes de séquence »,
    « deux séquences »…) ; 1 par défaut, borné entre 1 et 10."""
    if not text:
        return 1
    normalized = unicodedata.normalize("NFKD", text.lower())
    normalized = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    match = _SEQUENCE_RE.search(normalized)
    if not match:
        return 1
    token = match.group(1)
    count = int(token) if token.isdigit() else _SEQUENCE_WORDS[token]
    return max(1, min(count, 10))


def analyze(description: str, answers: dict[str, str] | None = None) -> ProjectRequirements:
    """Étape 2 (Membre 1) : extraction des besoins, classification ML incluse."""
    from src.services.requirements_analyzer import analyze_requirements

    requirements = analyze_requirements(description, answers)
    context = description + " " + " ".join((answers or {}).values())
    requirements.sequence_count = extract_sequence_count(context)

    # Scénarios de séquence explicitement demandés (best effort, non bloquant)
    from src.services.scenario_extractor import extract_sequence_scenarios

    scenarios = extract_sequence_scenarios(context)
    if scenarios:
        requirements.sequence_scenarios = scenarios
        requirements.sequence_count = max(requirements.sequence_count, min(len(scenarios), 10))
        log.info("%d scénario(s) de séquence extrait(s) de la description.", len(scenarios))
    return requirements


def design(requirements: ProjectRequirements) -> ArchitectureModel:
    """Étapes 3-6 (Membres 2 et 3) : architecture, composants, comparaison, validation."""
    from src.engine.architecture.architecture_engine import build_architecture
    from src.engine.evaluation.solution_comparator import compare_solutions
    from src.engine.evaluation.validator import validate_model

    model = build_architecture(requirements)
    model.comparisons = compare_solutions(model)
    model.validation = validate_model(model)
    return model


def render(model: ArchitectureModel) -> ArchitectureModel:
    """Étapes 7-8 (Membres 2 et 3) : diagrammes Mermaid."""
    from src.generators.c4_generator import generate_c4_diagram
    from src.generators.component_generator import generate_component
    from src.generators.sequence_generator import generate_sequence_diagrams

    model.diagrams.c4_container = generate_c4_diagram(model)
    model.diagrams.component = generate_component(model)
    model.diagrams.sequences = generate_sequence_diagrams(
        model, count=model.requirements.sequence_count)
    return model


def run_pipeline(description: str, answers: dict[str, str] | None = None) -> ArchitectureModel:
    """Pipeline complet."""
    return render(design(analyze(description, answers)))
