import json
from pathlib import Path

from src.core.schemas import ArchitectureModel

FIXTURE = Path(__file__).parent / "fixtures" / "sample_model.json"


def test_sample_model_is_valid():
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    model = ArchitectureModel.model_validate(data)
    assert model.style.name.value == "modular_monolith"
    assert len(model.components) >= 1


def test_relationships_reference_existing_components():
    model = ArchitectureModel.model_validate(json.loads(FIXTURE.read_text(encoding="utf-8")))
    ids = {c.id for c in model.components}
    for rel in model.relationships:
        assert rel.source in ids and rel.target in ids
