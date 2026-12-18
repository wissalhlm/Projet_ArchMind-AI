"""Tests des générateurs de diagrammes.

Section UML Component : Membre 2. Les sections C4 et Sequence appartiennent au Membre 3.
"""
import json
from pathlib import Path

import pytest

from src.core.schemas import (
    ArchitectureModel,
    ProjectRequirements,
    SequenceScenario,
    SequenceStep,
)
from src.engine.architecture import ArchitectureEngine
from src.generators.component_generator import (
    ComponentDiagramGenerator,
    escape_label,
    generate_component,
    safe_id,
)
from src.generators.sequence_generator import generate_sequence_diagrams
from src.pipeline import extract_sequence_count

FIXTURES = Path(__file__).parent / "fixtures"
PROJECTS = ["task_manager", "elearning", "ecommerce", "medical_appointments", "banking_incomplete"]


def load(name: str) -> ProjectRequirements:
    data = json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))
    return ProjectRequirements.model_validate(data.get("requirements", data))


def sample_model() -> ArchitectureModel:
    return ArchitectureModel.model_validate_json((FIXTURES / "sample_model.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def engine():
    return ArchitectureEngine()


# =========================== UML Component (Membre 2) =========================== #
class TestComponentDiagram:
    def test_works_on_team_sample_model(self):
        code = generate_component(sample_model())
        assert "flowchart LR" in code
        for cid in ("frontend", "backend", "auth", "db", "video"):
            assert safe_id(cid) in code

    @pytest.mark.parametrize("name", PROJECTS)
    def test_all_components_and_relations_rendered(self, engine, name):
        model = engine.build(load(name))
        code = generate_component(model)
        for c in model.components:
            assert safe_id(c.id) in code
        edges = [line for line in code.splitlines() if "-->" in line or "-.->" in line]
        assert len(edges) == len(model.relationships)

    def test_async_edges_dashed(self, engine):
        model = engine.build(load("ecommerce"))
        n_async = sum(r.type.value in ("publishes", "subscribes") for r in model.relationships)
        assert n_async > 0 and generate_component(model).count("-.->") == n_async

    def test_modules_grouped_in_backend(self, engine):
        code = generate_component(engine.build(load("elearning")))
        assert "subgraph c_backend_box" in code
        assert code.count("subgraph") == code.count("\n    end")

    def test_database_is_cylinder(self, engine):
        assert 'c_db[("' in generate_component(engine.build(load("task_manager")))

    def test_technologies_can_be_hidden(self, engine):
        model = engine.build(load("task_manager"))
        assert "<i>[" in generate_component(model)
        assert "<i>[" not in generate_component(model, show_technologies=False)

    def test_returns_string_for_pipeline(self):
        # src/pipeline.py : model.diagrams.component = generate_component(model)
        model = sample_model()
        code = generate_component(model)
        assert isinstance(code, str) and code.startswith("---")
        assert model.diagrams.component is None  # le générateur ne modifie pas le modèle

    def test_invalid_direction(self):
        with pytest.raises(ValueError):
            ComponentDiagramGenerator(direction="XX")

    @pytest.mark.parametrize("raw,expected", [('a "b"', "a &quot;b&quot;"), ("a|b", "a&#124;b"), ("<x>", "&lt;x&gt;")])
    def test_escape_label(self, raw, expected):
        assert escape_label(raw) == expected

    def test_safe_id_avoids_reserved_words(self):
        assert safe_id("end") == "c_end"


# =========================== UML Sequence (Membre 3) =========================== #
class TestSequenceDiagrams:
    def test_count_diagrams_from_real_relationships(self, engine):
        model = engine.build(load("task_manager"))
        codes = generate_sequence_diagrams(model, count=3)
        assert len(codes) == 3
        for code in codes:
            assert code.startswith("sequenceDiagram")
            # les participants sont de vrais composants du modèle
            for c in model.components:
                if safe_id(c.id) in code:
                    break
            else:
                pytest.fail("aucun composant du modèle dans le diagramme")

    def test_requested_scenarios_are_rendered(self, engine):
        model = engine.build(load("elearning"))
        model.requirements.sequence_scenarios = [SequenceScenario(
            title="Passer un examen",
            steps=[
                SequenceStep(sender="étudiant", receiver="frontend", message="Lance l'examen"),
                SequenceStep(sender="frontend", receiver="backend", message="POST /exam"),
                SequenceStep(sender="backend", receiver="db", message="Enregistre la note",
                             response="Note enregistrée"),
                SequenceStep(sender="backend", receiver="frontend", message="Échec si temps dépassé",
                             fragment="alt", condition="temps écoulé"),
                SequenceStep(sender="frontend", receiver="étudiant", message="Refus", fragment="end"),
            ],
        )]
        code = generate_sequence_diagrams(model, count=1)[0]
        assert "actor" in code                      # l'étudiant est un acteur
        assert "alt temps écoulé" in code           # fragment alternatif
        assert "-->>" in code                       # réponse
        assert safe_id("frontend") in code and safe_id("db") in code

    def test_generic_fallback_without_scenarios(self, engine):
        model = engine.build(load("task_manager"))
        codes = generate_sequence_diagrams(model, count=2)
        assert len(codes) == 2 and all(c.startswith("sequenceDiagram") for c in codes)


class TestSequenceCount:
    @pytest.mark.parametrize("text,expected", [
        ("génère 3 diagrammes de séquence", 3),
        ("deux diagrammes UML de Séquence distincts", 2),
        ("une séquence", 1),
        ("plusieurs séquences", 3),
        ("20 000 utilisateurs, 2 000 commandes", 1),
        ("rien à propos", 1),
    ])
    def test_extract_sequence_count(self, text, expected):
        assert extract_sequence_count(text) == expected