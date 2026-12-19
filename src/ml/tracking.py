"""Suivi d'expériences MLflow — optionnel.

MLflow n'est pas une dépendance obligatoire du projet : si le paquet est absent,
ou si ARCHMIND_MLFLOW=0, toutes les fonctions sont des no-ops silencieuses et
l'entraînement fonctionne exactement comme avant.

Les runs sont stockés localement dans <projet>/mlflow.db (SQLite — backend
recommandé par MLflow 3, aucun serveur requis) :

    pip install mlflow
    python -m src.ml.train            # run « classifier_exigences »
    python -m src.ml.train_effort     # runs « effort_detailed_fp » / « effort_size_multisource »
    mlflow ui                         # comparaison visuelle des expériences
"""
from __future__ import annotations

import logging
import os
import re
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

log = logging.getLogger(__name__)

_ENABLED = os.getenv("ARCHMIND_MLFLOW", "1").strip().lower() not in {"0", "false", "no", "off"}


def _mlflow():
    """Importe mlflow et pointe le tracking URI vers <projet>/mlruns, ou None."""
    if not _ENABLED:
        return None
    try:
        import mlflow
    except ImportError:
        return None
    try:
        from config.settings import BASE_DIR

        mlflow.set_tracking_uri(f"sqlite:///{(BASE_DIR / 'mlflow.db').resolve()}")
    except Exception as exc:  # jamais bloquant
        log.warning("MLflow : tracking URI non configuré (%s).", exc)
    return mlflow


@contextmanager
def run(experiment: str) -> Iterator[object | None]:
    """Ouvre un run MLflow nommé `experiment` ; yield None si indisponible."""
    mlflow = _mlflow()
    if mlflow is None:
        log.info("MLflow absent ou désactivé : run « %s » ignoré.", experiment)
        yield None
        return
    try:
        mlflow.set_experiment(experiment)
        with mlflow.start_run(run_name=experiment) as active:
            yield active
    except Exception as exc:  # mlflow ne doit jamais faire échouer l'entraînement
        log.warning("Run MLflow « %s » ignoré : %s", experiment, exc)
        yield None


def _active():
    """Le module mlflow si un run est actif, sinon None."""
    mlflow = _mlflow()
    if mlflow is None:
        return None
    try:
        return mlflow if mlflow.active_run() is not None else None
    except Exception:
        return None


def _safe_key(key: str) -> str:
    return re.sub(r"[^A-Za-z0-9_\-\.]", "_", str(key))


def log_params(params: dict) -> None:
    mlflow = _active()
    if mlflow is not None:
        try:
            mlflow.log_params({str(k): str(v) for k, v in params.items()})
        except Exception as exc:
            log.warning("MLflow log_params ignoré : %s", exc)


def log_metrics(flat_metrics: dict) -> None:
    """Log des métriques numériques ; les clés sont nettoyées et préfixables."""
    mlflow = _active()
    if mlflow is None:
        return
    try:
        clean = {
            _safe_key(k): float(v)
            for k, v in flat_metrics.items()
            if isinstance(v, (int, float)) and not isinstance(v, bool)
        }
        if clean:
            mlflow.log_metrics(clean)
    except Exception as exc:
        log.warning("MLflow log_metrics ignoré : %s", exc)


def log_model(model: object, artifact_path: str, **kwargs) -> None:
    """Versionne un modèle sklearn via mlflow.sklearn.log_model."""
    mlflow = _active()
    if mlflow is None:
        return
    try:
        mlflow.sklearn.log_model(model, name=artifact_path, **kwargs)
    except Exception as exc:
        log.warning("MLflow log_model « %s » ignoré : %s", artifact_path, exc)


def log_artifact(path: str | Path) -> None:
    mlflow = _active()
    if mlflow is None:
        return
    try:
        mlflow.log_artifact(str(path))
    except Exception as exc:
        log.warning("MLflow log_artifact « %s » ignoré : %s", path, exc)
