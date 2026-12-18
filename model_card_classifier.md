---
license: mit
language:
  - fr
  - en
tags:
  - scikit-learn
  - text-classification
  - requirements-engineering
  - software-architecture
  - tfidf
  - french
---

# ArchMind AI — Classifieur d'exigences logicielles

Second avis de Machine Learning du pipeline ArchMind AI : pour chaque besoin extrait
par le LLM, ce classifieur prédit sa catégorie et attribue une confiance, puis signale
les désaccords à l'utilisateur (« ML = perception, LLM = raisonnement, l'humain arbitre »).

## Fichiers inclus

| Fichier | Rôle | Algorithme |
|---|---|---|
| `classifier_svm.joblib` | Classe prédite (12 labels) | Pipeline TF-IDF → SVM linéaire |
| `classifier_logreg.joblib` | Probabilités / score de confiance | Régression logistique non pondérée |
| `metrics.json` | Toutes les métriques d'entraînement | JSON |
| `rapport_entrainement.md` | Rapport complet avec matrices de confusion | Markdown |

## Données d'entraînement

- **Promise+** : 3 677 exigences anglaises annotées par des experts
- **Exigences FR traduites** : 359 exigences, pondérées ×3 pour l'équilibre linguistique
- **Test strict FR** : 122 exigences rédigées à la main, **jamais vues à l'entraînement**
- **Total modèle final** : 4 876 exigences

Les fichiers d'entraînement harmonisés (parquet) sont publiés dans
[WissalHalimi/archmind-datasets](https://huggingface.co/datasets/WissalHalimi/archmind-datasets)
(`exigences_entrainement.parquet`, `exigences_test_strict_fr.parquet`).

## Algorithme

Pipeline `FeatureUnion` scikit-learn :
- **TF-IDF mots** (1-2grammes) — capture le vocabulaire métier
- **TF-IDF caractères** (2-5grammes) — robuste aux variations FR/EN et aux fautes

Classifieur : `LinearSVC(class_weight="balanced")` — choisi après comparaison en
validation croisée 10 folds contre régression logistique et Random Forest.

## Métriques

### Baseline anglaise (Promise+, CV stratifiée 10 folds, n=3 677)

| Modèle | Accuracy | F1 pondéré | F1 macro | Fonctionnel/NF |
|---|---:|---:|---:|---:|
| **SVM linéaire** | **0,817** | **0,816** | 0,665 | **0,888** |
| Régression logistique | 0,752 | 0,763 | 0,626 | 0,837 |
| Random Forest | 0,766 | 0,762 | 0,613 | 0,826 |

### Modèle déployé bilingue — évaluation en français

| Évaluation | Accuracy (12 classes) | F1 pondéré | 5 catégories | Fonctionnel/NF |
|---|---:|---:|---:|---:|
| **Test strict** (122 exigences jamais vues) | 0,352 | 0,340 | 0,664 | **0,893** |
| Validation croisée 5 folds | 0,418 | 0,398 | 0,721 | **0,902** |

> **Lecture honnête** : la taxonomie fine (12 classes) est difficile sur petit dataset
> français — d'où le seuil de confiance à 60 % en production. La métrique utile est
> **fonctionnel vs non-fonctionnel ≥ 0,89**, fiable dans les deux régimes de test.

## Utilisation

```python
import joblib

# Classe prédite
clf = joblib.load("classifier_svm.joblib")
labels = clf.predict(["Le système doit répondre en moins de 2 secondes"])
# -> ['NFR_PERF']

# Confiance (probabilités)
proba = joblib.load("classifier_logreg.joblib")
confs = proba.predict_proba(["Le système doit chiffrer les données de santé"])
```

**Dépendances** : `scikit-learn==1.9.1`, `joblib`, `pandas`.
La version de scikit-learn doit correspondre à celle de l'entraînement.

## Limites

- Le classifieur produit un **second avis**, pas un verdict : l'humain arbitre en cas de désaccord.
- Accuracy 12 classes faible sur test strict FR (0,352) : taxonomie fine + petit dataset.
- Les besoins doivent être rédigés en français ou anglais ; autres langues non testées.
- `pickle`/`joblib` = exécution de code : ne charger que des fichiers de confiance.

## Entraînement et reproductibilité

```bash
python -m src.ml.prepare_data   # data/raw -> data/processed
python -m src.ml.train          # comparaison des modèles + déploiement
```

Seed fixe (42), suivi MLflow optionnel (`python -m src.ml.train` crée le run
`classifier_exigences` dans `mlflow.db`).

---

**Projet** : ArchMind AI — agent d'aide à la conception d'architecture logicielle,
développé par 3 étudiantes ingénieures (Wissal, Hajar, Samia).
