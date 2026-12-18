"""Upload des model cards sur Hugging Face + test de téléchargement.

Usage :
    .venv\\Scripts\\python.exe publish_cards.py

Prérequis : `pip install huggingface_hub` et un token HF avec accès en écriture
(variable HF_TOKEN ou `huggingface-cli login`).
"""
from huggingface_hub import HfApi, hf_hub_download
import joblib

PSEUDO = "WissalHalimi"

api = HfApi()

# --- Upload des model cards (README.md de chaque repo) ---
api.upload_file(path_or_fileobj="model_card_classifier.md",
                path_in_repo="README.md",
                repo_id=f"{PSEUDO}/archmind-classifier", repo_type="model")
api.upload_file(path_or_fileobj="model_card_effort.md",
                path_in_repo="README.md",
                repo_id=f"{PSEUDO}/archmind-effort", repo_type="model")
print("Model cards publiées.")

# --- Test : télécharger et charger chaque modèle ---
for repo, fname in [
    (f"{PSEUDO}/archmind-classifier", "classifier_svm.joblib"),
    (f"{PSEUDO}/archmind-effort", "effort_model.joblib"),
]:
    path = hf_hub_download(repo, fname, repo_type="model")
    obj = joblib.load(path)
    print(f"OK {repo}/{fname} ({path})")
