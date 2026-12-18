"""Tests du chargement des datasets d'effort PROMISE."""
from pathlib import Path

import pytest

from src.ml.effort_dataset import DATASET_FILES, china_frame, load_all, load_dataset

pytestmark = pytest.mark.skipif(
    not all(path.exists() for path in DATASET_FILES.values()),
    reason="datasets d'effort absents de data/raw",
)


def test_expected_dataset_sizes():
    expected = {"china": 499, "desharnais": 81, "maxwell": 62, "kitchenham": 145}
    for name, n in expected.items():
        df = load_dataset(name)
        assert len(df) == n, name
        assert (df["effort_hours"] > 0).all(), name
        assert (df["fp_size"] > 0).all(), name


def test_load_all_is_harmonized():
    df = load_all()
    assert len(df) == 787
    assert set(df["source"]) == {"china", "desharnais", "maxwell", "kitchenham"}
    assert df["effort_hours"].notna().all()
    assert df["fp_size"].notna().all()


def test_china_has_detailed_function_points():
    df = china_frame()
    for col in ["fp_ei", "fp_eo", "fp_eq", "fp_ilf", "fp_eif", "fp_ufp"]:
        assert col in df.columns
        assert df[col].notna().all()
