---
license: mit
language:
  - fr
tags:
  - scikit-learn
  - regression
  - effort-estimation
  - function-points
  - software-engineering
  - promise-dataset
---

# ArchMind AI — Estimateur d'effort de développement

Modèle de régression qui estime l'effort de développement en **heures-personnes**
à partir des points de fonction extraits de l'architecture logicielle générée.
Sortie : une **fourchette** (min – valeur centrale – max), jamais une durée garantie.

## Fichiers inclus

| Fichier | Rôle | Algorithme | Données |
|---|---|---|---|
| `effort_model.joblib` | Modèle principal | Random Forest sur composantes FP | China PROMISE (499 projets) |
| `effort_size_model.joblib` | Modèle taille-seule | Ridge sur log(points de fonction) | 787 projets, 4 sources |
| `effort_metrics.json` | Métriques CV + validation externe | JSON | — |
| `effort_report.md` | Rapport complet | Markdown | — |

Le jeu de données harmonisé (points de fonction + effort réel, 787 projets)
est publié dans
[WissalHalimi/archmind-datasets](https://huggingface.co/datasets/WissalHalimi/archmind-datasets)
(`effort_promesse_harmonise.parquet`).

## Features (points de fonction)

Comptage déterministe des besoins extraits (aucun LLM impliqué — pas d'hallucination
sur les chiffres) :

| Feature | Type de point de fonction | Poids |
|---|---|---|
| `fp_ei` | Entrées (créer, publier, payer…) | 4 |
| `fp_eo` | Sorties (rapports, notifications…) | 5 |
| `fp_eq` | Requêtes (consulter, rechercher…) | 4 |
| `fp_ilf` | Données internes (entités, BDD) | 10 |
| `fp_eif` | Interfaces externes (API, paiement…) | 7 |
| `log_ufp` | Total non ajusté (log1p) | — |

Cible : `log1p(effort_hours)` — transformation logarithmique pour stabiliser
la variance (efforts de ~50 à ~50 000 h-personnes).

## Métriques

### Validation croisée 5 folds

| Modèle | Jeu de données | MAE (h) | MAPE | R² | Médiane AE (h) |
|---|---|---:|---:|---:|---:|
| **Random Forest** | China, FP détaillés (499) | 2 527 | 115,3 % | 0,330 | 976 |
| HistGradientBoosting | idem | 2 760 | 129,5 % | 0,276 | 1 074 |
| Ridge log | idem | 2 695 | 109,5 % | 0,095 | 964 |
| **Ridge log** | Multi-sources (787) | 2 431 | 98,4 % | **0,521** | 986 |

### Validation externe — LeaveOneGroupOut par source

Le modèle taille-seule est entraîné **sans** la source testée :

| Source exclue | n | MAE (h) | MAPE | R² |
|---|---:|---:|---:|---:|
| China | 499 | 2 347 | 129,1 % | 0,509 |
| Desharnais | 81 | 3 190 | 57,5 % | -0,188 |
| Kitchenham | 145 | 1 577 | 109,2 % | **0,786** |
| Maxwell | 62 | 4 737 | 43,1 % | 0,208 |

## Utilisation

```python
import joblib

payload = joblib.load("effort_model.joblib")
# payload = {"model": <RandomForestRegressor>,
#            "feature_names": ["fp_ei","fp_eo","fp_eq","fp_ilf","fp_eif","log_ufp"],
#            "residual_q10": ..., "residual_q90": ...,
#            "trained_rows": 499, ...}

import numpy as np
X = np.array([[12, 8, 25, 4, 2, np.log1p(140)]])   # une architecture donnée
pred_log = payload["model"].predict(X)
effort_hours = max(np.expm1(pred_log[0]), 1.0)    # dé-transforme log1p
```

**Dépendances** : `scikit-learn==1.9.1`, `joblib`, `numpy`, `pandas`.

## Limites (honnêteté scientifique)

- **Ordre de grandeur indicatif** — R² ≈ 0,33-0,52 : la fourchette est large par design.
- Les datasets PROMISE sont anciens et industriels ; les projets étudiants sont plus petits.
- La conversion besoins → points de fonction est approximative (règles déterministes).
- `Desharnais` en validation externe donne R² négatif : la généralisation n'est pas uniforme.

## Entraînement et reproductibilité

```bash
python -m src.ml.train_effort   # -> models/, reports/ml/effort_report.md
```

Seed fixe (42), suivi MLflow optionnel (runs `effort_detailed_fp` et
`effort_size_multisource` dans `mlflow.db`).

---

**Projet** : ArchMind AI — agent d'aide à la conception d'architecture logicielle,
développé par 3 étudiantes ingénieures (Wissal, Hajar, Samia).
