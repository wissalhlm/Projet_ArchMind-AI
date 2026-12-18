"""Entraînement des estimateurs d'effort (heures-personnes).

Usage :
    python -m src.ml.train_effort

Sorties :
    models/effort_model.joblib       modèle principal (China, composantes FP)
    models/effort_size_model.joblib  modèle taille-seule multi-sources
    models/effort_metrics.json       métriques CV et validation externe
    reports/ml/effort_report.md      rapport lisible
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, LeaveOneGroupOut
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.ml import tracking
from src.ml.effort_dataset import china_frame, load_all
from src.ml.paths import MODELS_DIR, REPORTS_DIR

SEED = 42
DETAILED_FEATURES = ["fp_ei", "fp_eo", "fp_eq", "fp_ilf", "fp_eif", "log_ufp"]
SIZE_FEATURES = ["log_fp_size"]


def _log_effort(df: pd.DataFrame) -> np.ndarray:
    return np.log1p(df["effort_hours"].to_numpy(dtype=float))


def _hours(pred_log: np.ndarray) -> np.ndarray:
    return np.maximum(np.expm1(np.asarray(pred_log)), 1.0)


def _metrics(y_true_hours: np.ndarray, y_pred_hours: np.ndarray) -> dict:
    y_true_hours = np.asarray(y_true_hours, dtype=float)
    y_pred_hours = np.asarray(y_pred_hours, dtype=float)
    mae = float(mean_absolute_error(y_true_hours, y_pred_hours))
    rmse = float(np.sqrt(mean_squared_error(y_true_hours, y_pred_hours)))
    mape = float(np.mean(np.abs((y_true_hours - y_pred_hours) / np.maximum(y_true_hours, 1.0))) * 100)
    r2 = float(r2_score(y_true_hours, y_pred_hours))
    return {
        "mae_hours": round(mae, 2),
        "rmse_hours": round(rmse, 2),
        "mape_percent": round(mape, 2),
        "r2": round(r2, 3),
        "median_abs_error_hours": round(float(np.median(np.abs(y_true_hours - y_pred_hours))), 2),
    }


def _model_zoo() -> dict:
    return {
        "random_forest": RandomForestRegressor(
            n_estimators=300, min_samples_leaf=3, random_state=SEED, n_jobs=-1
        ),
        "hist_gradient_boosting": HistGradientBoostingRegressor(
            max_iter=250, learning_rate=0.06, max_leaf_nodes=15,
            l2_regularization=0.05, random_state=SEED
        ),
        "ridge_log": make_pipeline(StandardScaler(), Ridge(alpha=10.0)),
    }


def _cv_select(X: pd.DataFrame, y_log: np.ndarray) -> tuple[str, dict, object, np.ndarray]:
    cv = KFold(n_splits=5, shuffle=True, random_state=SEED)
    results, oofs = {}, {}
    for name, model in _model_zoo().items():
        pred_log = np.zeros_like(y_log)
        for train_idx, test_idx in cv.split(X):
            m = _clone(model)
            m.fit(X.iloc[train_idx], y_log[train_idx])
            pred_log[test_idx] = m.predict(X.iloc[test_idx])
        metrics = _metrics(_hours(y_log), _hours(pred_log))
        results[name] = metrics
        oofs[name] = pred_log
        print(f"[cv] {name:24s} MAE {metrics['mae_hours']:9.1f} h  MAPE {metrics['mape_percent']:5.1f}%  R2 {metrics['r2']:.3f}")
    best_name = min(results, key=lambda n: results[n]["mae_hours"])
    return best_name, results, _clone(_model_zoo()[best_name]), oofs[best_name]


def _clone(model):
    from sklearn.base import clone

    return clone(model)


def train_detailed() -> dict:
    df = china_frame()
    df["log_ufp"] = np.log1p(df["fp_ufp"].astype(float))
    X = df[DETAILED_FEATURES]
    y_log = _log_effort(df)
    y_hours = df["effort_hours"].to_numpy(dtype=float)

    best_name, cv_results, model, oof_log = _cv_select(X, y_log)
    model.fit(X, y_log)

    residuals = y_log - oof_log
    q10, q90 = np.quantile(residuals, [0.10, 0.90])
    payload = {
        "kind": "china_detailed_fp",
        "model_name": best_name,
        "feature_names": DETAILED_FEATURES,
        "model": model,
        "residual_q10": float(q10),
        "residual_q90": float(q90),
        "trained_rows": int(len(df)),
        "cv_metrics": cv_results[best_name],
        "all_cv_metrics": cv_results,
    }
    return payload


def train_size_model() -> tuple[dict, dict]:
    df = load_all()
    df["log_fp_size"] = np.log1p(df["fp_size"].astype(float))
    X = df[SIZE_FEATURES]
    y_log = _log_effort(df)
    y_hours = df["effort_hours"].to_numpy(dtype=float)

    best_name, cv_results, model, _ = _cv_select(X, y_log)
    model.fit(X, y_log)

    logo = LeaveOneGroupOut()
    external = {}
    for train_idx, test_idx in logo.split(X, y_hours, groups=df["source"]):
        source = str(df.iloc[test_idx]["source"].iloc[0])
        m = _clone(model)
        m.fit(X.iloc[train_idx], y_log[train_idx])
        pred_hours = _hours(m.predict(X.iloc[test_idx]))
        external[source] = _metrics(y_hours[test_idx], pred_hours)
        print(f"[external] test={source:10s} n={len(test_idx):3d} MAE {external[source]['mae_hours']:9.1f} h")

    payload = {
        "kind": "size_only_multisource",
        "model_name": best_name,
        "feature_names": SIZE_FEATURES,
        "model": model,
        "trained_rows": int(len(df)),
        "cv_metrics": cv_results[best_name],
        "all_cv_metrics": cv_results,
        "external_metrics": external,
    }
    return payload, {"cv": cv_results, "external": external}


def _fmt_metrics(m: dict) -> str:
    return (f"MAE {m['mae_hours']:.0f} h | RMSE {m['rmse_hours']:.0f} h | "
            f"MAPE {m['mape_percent']:.1f}% | R² {m['r2']:.3f}")


def write_report(detailed: dict, size: dict, size_metrics: dict) -> Path:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# Rapport d'entraînement — estimation d'effort ({date.today().isoformat()})",
        "",
        "Cible : effort réel en **heures-personnes**. Modélisation en `log1p(effort)`.",
        "",
        "## 1. Modèle principal : China + composantes de points de fonction",
        "",
        f"- Lignes : {detailed['trained_rows']}",
        f"- Features : `{', '.join(detailed['feature_names'])}`",
        f"- Modèle retenu : **{detailed['model_name']}**",
        f"- Validation croisée 5 folds : {_fmt_metrics(detailed['cv_metrics'])}",
        "",
        "| Modèle testé | MAE (h) | MAPE | R² |",
        "|---|---:|---:|---:|",
    ]
    for name, m in detailed["all_cv_metrics"].items():
        lines.append(f"| {name} | {m['mae_hours']} | {m['mape_percent']}% | {m['r2']} |")

    lines += [
        "",
        "## 2. Validation externe : modèle taille-seule multi-sources",
        "",
        f"- Lignes : {size['trained_rows']}",
        f"- Features : `{', '.join(size['feature_names'])}`",
        f"- Modèle retenu : **{size['model_name']}**",
        f"- Validation croisée 5 folds : {_fmt_metrics(size['cv_metrics'])}",
        "",
        "| Source laissée de côté | n | MAE (h) | MAPE | R² |",
        "|---|---:|---:|---:|---:|",
    ]
    source_counts = load_all()["source"].value_counts().to_dict()
    for source, m in size_metrics["external"].items():
        n = int(source_counts.get(source, 0))
        lines.append(f"| {source} | {n} | {m['mae_hours']} | {m['mape_percent']}% | {m['r2']} |")

    lines += [
        "",
        "## Limites",
        "",
        "- Les datasets PROMISE sont anciens et industriels ; les projets ArchMind AI sont souvent plus petits.",
        "- La traduction besoins -> points de fonction est approximative : la sortie doit être présentée comme une fourchette, pas comme une durée garantie.",
        "- `Duration`, productivités et estimations humaines existantes ont été exclues pour éviter les fuites.",
        "",
    ]
    path = REPORTS_DIR / "effort_report.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def main() -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    detailed = train_detailed()
    size, size_metrics = train_size_model()

    joblib.dump(detailed, MODELS_DIR / "effort_model.joblib", compress=3)
    joblib.dump(size, MODELS_DIR / "effort_size_model.joblib", compress=3)

    metrics = {
        "date": date.today().isoformat(),
        "detailed_china": {
            "model": detailed["model_name"],
            "features": detailed["feature_names"],
            "trained_rows": detailed["trained_rows"],
            "cv": detailed["cv_metrics"],
            "all_cv": detailed["all_cv_metrics"],
            "residual_interval_log": [detailed["residual_q10"], detailed["residual_q90"]],
        },
        "size_multisource": {
            "model": size["model_name"],
            "features": size["feature_names"],
            "trained_rows": size["trained_rows"],
            "cv": size["cv_metrics"],
            "all_cv": size["all_cv_metrics"],
            "external": size_metrics["external"],
        },
    }
    (MODELS_DIR / "effort_metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    report = write_report(detailed, size, size_metrics)
    print(f"Modèle effort -> {MODELS_DIR / 'effort_model.joblib'}")
    print(f"Métriques    -> {MODELS_DIR / 'effort_metrics.json'}")
    print(f"Rapport      -> {report}")

    # Suivi d'expériences MLflow (optionnel : no-op si mlflow absent ou ARCHMIND_MLFLOW=0)
    for run_name, payload, model_file, flat in (
        ("effort_detailed_fp", detailed, "effort_model.joblib", {
            **{f"cv_{k}": v for k, v in detailed["cv_metrics"].items()},
            **{f"allcv_{name}_{k}": v for name, m in detailed["all_cv_metrics"].items() for k, v in m.items()},
        }),
        ("effort_size_multisource", size, "effort_size_model.joblib", {
            **{f"cv_{k}": v for k, v in size["cv_metrics"].items()},
            **{f"allcv_{name}_{k}": v for name, m in size["all_cv_metrics"].items() for k, v in m.items()},
            **{f"ext_{src}_{k}": v for src, m in size_metrics["external"].items() for k, v in m.items()},
        }),
    ):
        with tracking.run(run_name):
            tracking.log_params({
                "seed": SEED,
                "model": payload["model_name"],
                "features": ", ".join(payload["feature_names"]),
                "trained_rows": payload["trained_rows"],
            })
            tracking.log_metrics(flat)
            tracking.log_artifact(MODELS_DIR / model_file)
            tracking.log_artifact(MODELS_DIR / "effort_metrics.json")


if __name__ == "__main__":
    main()
