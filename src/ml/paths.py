"""Chemins du module ML, relatifs à la racine du projet (fonctionne sur toute machine)."""
from config.settings import BASE_DIR

DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
EXAMPLES_DIR = DATA_DIR / "examples"
MODELS_DIR = BASE_DIR / "models"
REPORTS_DIR = BASE_DIR / "reports" / "ml"

# Modèle déployé (produit par `python -m src.ml.train`)
CLASSIFIER_PATH = MODELS_DIR / "classifier_svm.joblib"        # classe prédite
PROBA_MODEL_PATH = MODELS_DIR / "classifier_logreg.joblib"    # probabilités (confiance)
METRICS_PATH = MODELS_DIR / "metrics.json"                    # résultats d'évaluation

# Estimateur d'effort (produit par `python -m src.ml.train_effort`)
EFFORT_MODEL_PATH = MODELS_DIR / "effort_model.joblib"
EFFORT_SIZE_MODEL_PATH = MODELS_DIR / "effort_size_model.joblib"
EFFORT_METRICS_PATH = MODELS_DIR / "effort_metrics.json"
