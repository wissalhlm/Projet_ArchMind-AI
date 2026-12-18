---
license: other
language:
  - fr
  - en
task_categories:
  - text-classification
  - tabular-regression
tags:
  - requirements-engineering
  - software-architecture
  - function-points
  - effort-estimation
  - PROMISE
  - scikit-learn
size_categories:
  - 1K<n<10K
---

# ArchMind AI — Datasets d'entraînement (exigences + effort)

Jeux de données utilisés pour entraîner les modèles ML du projet **ArchMind AI**
(agent d'aide à la conception d'architecture logicielle, EMSI) :

- **Classifieur d'exigences** → [WissalHalimi/archmind-classifier](https://huggingface.co/WissalHalimi/archmind-classifier)
- **Estimateur d'effort** → [WissalHalimi/archmind-effort](https://huggingface.co/WissalHalimi/archmind-effort)

Ce dépôt contient les fichiers **prétraités et harmonisés** (parquet). Les données
brutes d'origine (ARFF, Excel) restent dans le dépôt projet.

## Contenu

| Fichier | Contenu | Lignes | Usage |
|---|---|---:|---|
| `data/exigences_entrainement.parquet` | Exigences annotées : Promise+ (anglais) + traductions françaises | 4 036 | Entraînement du classifieur |
| `data/exigences_test_strict_fr.parquet` | 122 exigences françaises rédigées à la main | 122 | **Test strict** : jamais vues par le modèle évalué |
| `data/exigences_autres_sources.parquet` | PROMISE NFR, DCAI24, NICE — harmonisées, dédupliquées | 1 605 | Exploration / non utilisé pour le modèle final |
| `data/effort_promesse_harmonise.parquet` | 787 projets réels : points de fonction + effort réel (h-personnes) | 787 | Entraînement des estimateurs d'effort |

## Schéma — exigences

| Colonne | Description |
|---|---|
| `project_id` | Identifiant projet d'origine (chaîne, préfixé par la source si besoin) |
| `text` | Texte de l'exigence (FR ou EN) |
| `text_en` | Texte anglais d'origine (traductions FR uniquement, sinon vide) |
| `label` | Classe fine : `F` (fonctionnelle) ou NFR `A, FT, L, LF, MN, O, PE, PO, SC, SE, US` |
| `fr_nfr` | Regroupement binaire : `FR` ou `NFR` |
| `source` | Dataset d'origine : `promise_plus`, `promise_nfr`, `dcai24`, `nice_single`, `exigences_fr_traduites`, `exigences_fr_sample` |
| `lang` | `en` ou `fr` |
| `sample_weight` | Poids d'entraînement (traductions FR pondérées ×3 pour l'équilibre linguistique) |

## Schéma — effort

| Colonne | Description |
|---|---|
| `source` | `china`, `desharnais`, `maxwell`, `kitchenham` |
| `project_id` | Identifiant projet |
| `effort_hours` | **Cible** : effort réel en heures-personnes |
| `fp_size` | Taille fonctionnelle (points de fonction ajustés ou AFP) |
| `fp_ei, fp_eo, fp_eq` | Entrées / Sorties / Requêtes (détaillé : China uniquement) |
| `fp_ilf, fp_eif` | Fichiers internes / Interfaces externes (China uniquement) |
| `fp_ufp` | Total des points de fonction non ajustés |
| `language, transactions, entities` | Descripteurs Desharnais (sinon vides) |

Seules les informations **disponibles avant le projet** sont conservées (taille
fonctionnelle, compteurs FP) : durées réelles et estimations humaines d'origine
sont exclues pour éviter les fuites de données.

## Sources et licences

Toutes les données dérivent de jeux de recherche publics. Licence `other` :
**usage académique/recherche** — les conditions exactes dépendent de chaque source
amont ; citer les originaux ci-dessous.

| Source | Contenu | Référence |
|---|---|---|
| Promise+ | 3 677 exigences annotées par experts (12 classes), anglais | datasets PROMISE, extension 2024 |
| PROMISE NFR (Cleland-Huang) | 622 exigences NFR, anglais | IEEE Requirements Engineering 2007 |
| NICE (ICSE 2025) | Exigences multi-label relues | dataset ICSE 2025 |
| DCAI24 | Fusion PROMISE+PURE+SecReq, 2025 | dataset DCAI24 |
| PROMISE effort | China (499), Desharnais (81), Maxwell (62), Kitchenham (145) | datasets PROMISE (points de fonction) |
| Exigences FR | 359 traduites + 122 rédigées à la main | **propriété du projet** (EMSI) |

## Protocole d'évaluation (important pour interpréter les métriques)

- **Test strict** : un modèle entraîné sur `exigences_entrainement.parquet` est
  évalué sur `exigences_test_strict_fr.parquet` (122 exigences jamais vues).
  Résultat : F/NF = 0,893 ; accuracy 12 classes = 0,352 (taxonomie fine difficile
  sur petit jeu FR).
- **Validation croisée 5 folds** sur les exigences FR rédigées : F/NF = 0,902.
- Le **modèle déployé final** est ensuite réentraîné sur l'ensemble (y compris
  les 122 FR) — les métriques ci-dessus évaluent le protocole, pas le modèle final.
- **Effort** : validation croisée 5 folds (R² ≈ 0,33 sur China détaillé,
  R² ≈ 0,52 sur taille-seule multi-sources) + Leave-One-Group-Out par source.
  Chiffres exacts : `models/effort_metrics.json` dans le projet.

## Utilisation

```python
from huggingface_hub import hf_hub_download
import pandas as pd

path = hf_hub_download("WissalHalimi/archmind-datasets",
                       "data/exigences_entrainement.parquet", repo_type="dataset")
df = pd.read_parquet(path)

# effort
path = hf_hub_download("WissalHalimi/archmind-datasets",
                       "data/effort_promesse_harmonise.parquet", repo_type="dataset")
eff = pd.read_parquet(path)
```

Ou en local avec `datasets` : `load_dataset("WissalHalimi/archmind-datasets")`.

## Limites

- Datasets PROMISE anciens et industriels ; les projets étudiants sont plus petits
  et moins homogènes — les estimations d'effort restent des **ordres de grandeur**.
- La taxonomie fine (12 classes) est déséquilibrée ; la métrique robuste est
  fonctionnel vs non-fonctionnel (≥ 0,89).
- Les traductions françaises ont été produites pour le projet (qualité non revue
  par des experts FR natifs).
- Les fichiers `autres_sources` sont fournis pour transparence mais n'ont pas
  servi à entraîner le modèle déployé.

## Crédits

Projet académique **ArchMind AI** — 3 étudiantes ingénieures (Wissal, Hajar, Samia), EMSI.
Code et pipeline : https://github.com/ (voir README du projet).
