"""Chargement et harmonisation des datasets d'estimation d'effort.

Sources UTILISÉES (données réelles d'effort) :
  - china.arff       : ~499 projets, points de fonction détaillés, effort en heures-personnes
  - desharnais.csv   : 81 projets, points de fonction agrégés, effort en heures-personnes
  - maxwell.arff     : 62 projets, taille en points de fonction, effort en heures-personnes
  - kitchenham.arff  : 145 projets, AFP et effort réel (validation externe)

Le schéma commun conserve uniquement des informations disponibles AVANT le projet :
la taille fonctionnelle et les compteurs FP. Les durées réelles, productivités et
estimations humaines déjà produites sont exclues pour éviter les fuites.
"""
from __future__ import annotations

import csv
import io
from pathlib import Path

import numpy as np
import pandas as pd

from src.ml.paths import RAW_DIR

DATASET_FILES = {
    "china": RAW_DIR / "china.arff",
    "desharnais": RAW_DIR / "desharnais.csv",
    "maxwell": RAW_DIR / "maxwell.arff",
    "kitchenham": RAW_DIR / "kitchenham.arff",
}

COMMON_COLUMNS = [
    "source",
    "project_id",
    "effort_hours",
    "fp_size",
    "fp_ei",
    "fp_eo",
    "fp_eq",
    "fp_ilf",
    "fp_eif",
    "fp_ufp",
    "language",
    "transactions",
    "entities",
]


def _num(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series.replace("?", np.nan), errors="coerce")


def read_arff(path: Path) -> pd.DataFrame:
    """Lecteur ARFF minimal pour les fichiers PROMISE utilisés ici."""
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    attrs: list[str] = []
    records: list[list[str]] = []
    in_data = False

    for line in lines:
        if not in_data:
            lowered = line.lower()
            if lowered.startswith("@attribute"):
                parts = line.split(None, 2)
                if len(parts) >= 2:
                    attrs.append(parts[1].strip().strip('"`'))
            elif lowered.startswith("@data"):
                in_data = True
            continue
        if not line.strip() or line.strip().startswith("%"):
            continue
        row = next(csv.reader(io.StringIO(line)))
        records.append((row + [""] * len(attrs))[: len(attrs)])

    if not attrs or not records:
        raise ValueError(f"Fichier ARFF vide ou invalide : {path}")

    df = pd.DataFrame(records, columns=attrs)
    for col in df.columns:
        df[col] = _num(df[col])
    return df


def _empty_common(source: str, n: int) -> pd.DataFrame:
    return pd.DataFrame({"source": [source] * n})


def normalize_china(df: pd.DataFrame) -> pd.DataFrame:
    ei, eo, eq = _num(df["Input"]), _num(df["Output"]), _num(df["Enquiry"])
    ilf, eif = _num(df["File"]), _num(df["Interface"])
    out = _empty_common("china", len(df))
    out["project_id"] = _num(df["ID"]).astype("Int64")
    out["effort_hours"] = _num(df["Effort"])
    out["fp_size"] = _num(df["AFP"])
    out["fp_ei"], out["fp_eo"], out["fp_eq"] = ei, eo, eq
    out["fp_ilf"], out["fp_eif"] = ilf, eif
    out["fp_ufp"] = 4 * ei + 5 * eo + 4 * eq + 10 * ilf + 7 * eif
    return out


def normalize_desharnais(df: pd.DataFrame) -> pd.DataFrame:
    out = _empty_common("desharnais", len(df))
    out["project_id"] = _num(df.get("Project", df.get("id"))).astype("Int64")
    out["effort_hours"] = _num(df["Effort"])
    adjusted = _num(df.get("PointsAjust", df.get("PointsAdjust")))
    raw = _num(df.get("PointsNonAdjust", df.get("PointsNonAjust")))
    out["fp_size"] = adjusted.fillna(raw)
    out["language"] = _num(df.get("Language"))
    out["transactions"] = _num(df.get("Transactions"))
    out["entities"] = _num(df.get("Entities"))
    return out


def normalize_maxwell(df: pd.DataFrame) -> pd.DataFrame:
    out = _empty_common("maxwell", len(df))
    out["project_id"] = pd.Series(range(1, len(df) + 1), dtype="Int64")
    out["effort_hours"] = _num(df["Effort"])
    out["fp_size"] = _num(df["Size"])
    return out


def normalize_kitchenham(df: pd.DataFrame) -> pd.DataFrame:
    out = _empty_common("kitchenham", len(df))
    client = _num(df.get("Client.code")).fillna(0).astype(int).astype(str)
    project = _num(df.get("Project")).fillna(0).astype(int).astype(str)
    out["project_id"] = (client + "-" + project).astype("string")
    out["effort_hours"] = _num(df["Actual.effort"])
    out["fp_size"] = _num(df["Adjusted.function.points"])
    return out


def load_dataset(name: str) -> pd.DataFrame:
    """Charge un dataset et le ramène au schéma commun harmonisé."""
    path = DATASET_FILES[name]
    if name == "desharnais":
        df = pd.read_csv(path)
        return normalize_desharnais(df)
    df = read_arff(path)
    return {
        "china": normalize_china,
        "maxwell": normalize_maxwell,
        "kitchenham": normalize_kitchenham,
    }[name](df)


def load_all() -> pd.DataFrame:
    """Concatène les datasets normalisés et retire les lignes inexploitées."""
    frames = []
    for name in DATASET_FILES:
        path = DATASET_FILES[name]
        if not path.exists():
            continue
        frames.append(load_dataset(name))
    if not frames:
        raise FileNotFoundError("Aucun dataset d'effort trouvé dans data/raw")
    df = pd.concat(frames, ignore_index=True)
    df = df.dropna(subset=["effort_hours", "fp_size"])
    df = df[(df["effort_hours"] > 0) & (df["fp_size"] > 0)]
    return df[COMMON_COLUMNS].reset_index(drop=True)


def china_frame() -> pd.DataFrame:
    """Dataset principal : China avec les cinq composantes FP détaillées."""
    df = load_dataset("china")
    needed = ["fp_ei", "fp_eo", "fp_eq", "fp_ilf", "fp_eif", "fp_ufp", "effort_hours"]
    return df.dropna(subset=needed).reset_index(drop=True)
