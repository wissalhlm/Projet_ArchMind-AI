"""Tests de l'estimateur d'effort (module ML)."""
import json
from pathlib import Path

import pytest

from src.core.schemas import ArchitectureModel
from src.ml.effort_estimator import (
    build_effort_features,
    estimate_effort,
    extract_function_points,
)
from src.ml.paths import EFFORT_MODEL_PATH

FIXTURE = Path(__file__).parent / "fixtures" / "sample_model.json"


@pytest.fixture(scope="module")
def model():
    return ArchitectureModel.model_validate(json.loads(FIXTURE.read_text(encoding="utf-8")))


def test_function_points_detected(model):
    counts = extract_function_points(model.requirements, model)
    assert counts.ufp > 0
    assert counts.ei >= 1          # publication / gestion
    assert counts.eq >= 1          # consultation / suivi
    assert counts.ilf >= 1         # persistance


def test_ufp_formula(model):
    counts = extract_function_points(model.requirements, model)
    expected = 4 * counts.ei + 5 * counts.eo + 4 * counts.eq + 10 * counts.ilf + 7 * counts.eif
    assert counts.ufp == expected


def test_estimate_effort_returns_plausible_range(model):
    est = estimate_effort(model)
    assert est.effort_hours_min <= est.effort_hours_point <= est.effort_hours_max
    assert est.effort_hours_point > 0
    assert est.ufp == est.function_points["UFP"]
    assert est.confidence > 0


@pytest.mark.skipif(not EFFORT_MODEL_PATH.exists(), reason="modèle d'effort non entraîné")
def test_features_match_trained_model(model):
    import joblib

    payload = joblib.load(EFFORT_MODEL_PATH)
    counts = extract_function_points(model.requirements, model)
    features = build_effort_features(counts)
    assert set(features) == set(payload["feature_names"])


def test_report_contains_effort_section(model):
    from src.generators.report_generator import generate_markdown_report

    est = estimate_effort(model)
    report = generate_markdown_report(model, est)
    assert "## 9. Estimation d'effort" in report
    assert f"{est.effort_hours_min:.0f}" in report
    assert "## 9. Estimation d'effort" not in generate_markdown_report(model)


def test_small_project_warns_extrapolation(model):
    est = estimate_effort(model)
    if 0 < est.ufp < 50:
        assert any("extrapol" in w for w in est.warnings)
    assert est.team_size >= 1
