"""Construit et publie le dataset ArchMind sur Hugging Face.

Usage :
    .venv\\Scripts\\python.exe publish_dataset.py

Produit data/*.parquet dans .dataset_export/ puis les uploade dans le repo
dataset `WissalHalimi/archmind-datasets` (repo_type="dataset"), avec la
dataset card `dataset_card.md` comme README.md.

Prérequis : `pip install huggingface_hub pyarrow pandas` et un token HF
(variable HF_TOKEN ou `huggingface-cli login`).
"""
import shutil
from pathlib import Path

import pandas as pd
from huggingface_hub import HfApi

from src.ml.effort_dataset import load_all
from src.ml.prepare_data import normalize_text

PSEUDO = "WissalHalimi"
REPO = f"{PSEUDO}/archmind-datasets"
EXPORT = Path(".dataset_export")
PROCESSED = Path("data/processed")
WEIGHT_FR_TRANSLATED = 3  # même poids que dans src/ml/train.py


def exigences_frame() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Renvoie (entraînement, test_strict_fr, autres_sources)."""
    en = pd.read_csv(PROCESSED / "promise_plus.csv")
    fr_trad = pd.read_csv(PROCESSED / "exigences_fr_traduites.csv")
    fr_test = pd.read_csv(PROCESSED / "exigences_fr_sample.csv")

    def add_meta(df: pd.DataFrame, lang: str, weight: int) -> pd.DataFrame:
        df = df.copy()
        if "project_id" not in df.columns:
            df["project_id"] = pd.NA
        df["project_id"] = df["project_id"].astype("string")
        df["lang"] = lang
        df["sample_weight"] = weight
        if "text_en" not in df.columns:
            df["text_en"] = pd.NA
        return df

    train = pd.concat([
        add_meta(en, "en", 1),
        add_meta(fr_trad, "fr", WEIGHT_FR_TRANSLATED),
    ], ignore_index=True)

    test = add_meta(fr_test, "fr", 1)

    others = pd.concat([
        pd.read_csv(PROCESSED / name)
        for name in ("promise_nfr.csv", "dcai24.csv", "nice_single.csv")
    ], ignore_index=True)
    # déduplication par texte normalisé, hors recouvrement avec Promise+
    en_norms = set(en["text"].map(normalize_text))
    others["norm"] = others["text"].map(normalize_text)
    others = others[~others["norm"].isin(en_norms)]
    others = others.drop_duplicates(subset="norm").drop(columns="norm")
    others["project_id"] = others["project_id"].astype("string")
    others["lang"] = "en"
    others["sample_weight"] = 1
    if "text_en" not in others.columns:
        others["text_en"] = pd.NA
    others = others.reset_index(drop=True)

    return train, test, others


def effort_frame() -> pd.DataFrame:
    df = load_all().copy()
    df["project_id"] = df["project_id"].astype("string")
    return df.reset_index(drop=True)


def main() -> None:
    if EXPORT.exists():
        shutil.rmtree(EXPORT)
    (EXPORT / "data").mkdir(parents=True)

    train, test, others = exigences_frame()
    effort = effort_frame()

    cols = ["project_id", "text", "text_en", "label", "fr_nfr", "source", "lang", "sample_weight"]
    train[cols].to_parquet(EXPORT / "data/exigences_entrainement.parquet", index=False)
    test[cols].to_parquet(EXPORT / "data/exigences_test_strict_fr.parquet", index=False)
    others[cols].to_parquet(EXPORT / "data/exigences_autres_sources.parquet", index=False)
    effort.to_parquet(EXPORT / "data/effort_promesse_harmonise.parquet", index=False)

    print(f"exigences_entrainement      : {len(train)} lignes")
    print(f"exigences_test_strict_fr    : {len(test)} lignes")
    print(f"exigences_autres_sources    : {len(others)} lignes")
    print(f"effort_promesse_harmonise   : {len(effort)} lignes")

    api = HfApi()
    api.create_repo(REPO, repo_type="dataset", exist_ok=True)
    api.upload_folder(folder_path=str(EXPORT), path_in_repo="", repo_type="dataset", repo_id=REPO)
    api.upload_file(path_or_fileobj="dataset_card.md", path_in_repo="README.md",
                    repo_type="dataset", repo_id=REPO)

    files = api.list_repo_files(REPO, repo_type="dataset")
    print(f"\nPublié : https://huggingface.co/datasets/{REPO}")
    for f in files:
        print(f"  {f}")


if __name__ == "__main__":
    main()
