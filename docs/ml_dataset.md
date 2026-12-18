# Jeux de données du module ML

## Sources (data/raw)

| Dataset | Exigences | Classes | Licence | Source |
|---|---|---|---|---|
| PROMISE NFR (Cleland-Huang et al., 2007) | 625 | 12 | CC-BY-SA 3.0 | https://zenodo.org/records/268542 |
| Promise+ (2024), **jeu principal** | 3 677 | 12 | CC-BY 4.0 | https://zenodo.org/records/12805484 |
| NICE, multi-label (ICSE 2025) | 609 retenues | 12 | ouverte | https://zenodo.org/records/14590935 |
| DCAI24 (fusion PROMISE, PURE, SecReq…) | 3 361 retenues | 12 | CC-BY 4.0 | https://zenodo.org/records/15082900 |

Toutes les exigences sont en anglais. Aucune donnée personnelle.

## Données prétraitées (data/processed)

| Fichier | Contenu | Produit par |
|---|---|---|
| `promise_nfr.csv`, `promise_plus.csv`, `nice_single.csv`, `dcai24.csv` | sources normalisées (`text`, `label`, `fr_nfr`, `source`) | `python -m src.ml.prepare_data` |
| `requirements_all.csv` | fusion dédoublonnée (5 162 exigences) | `python -m src.ml.prepare_data` |
| `exigences_fr_sample.csv` | 122 exigences rédigées en français (10 à 11 par classe), **jeu de test français** | écrit à la main |
| `exigences_fr_traduites.csv` | 359 exigences de Promise+ traduites en français (30 par classe ; 29 pour FT), avec le texte anglais d'origine (`text_en`) | traduction (assistée par IA, relue) |

## Classes (variable cible `label`)

F fonctionnelle ; A disponibilité ; FT tolérance aux pannes ; L légale ; LF apparence ; MN maintenabilité ;
O opérationnelle ; PE performance ; PO portabilité ; SC scalabilité ; SE sécurité ; US utilisabilité.

Correspondance avec le contrat (`src/ml/taxonomy.py`) : PE → performance, SE → security, SC → scalability,
A et FT → availability, L → compliance, LF et US → usability, MN et PO → maintainability.

## Prétraitement

Lecture des formats ARFF, XLSX et CSV ; harmonisation des étiquettes vers les 12 classes ; suppression des
lignes vides ; dédoublonnage sur le texte normalisé (minuscules, sans accents ni ponctuation).
Vectorisation au moment de l'entraînement : TF-IDF mots (1-2 grammes) + caractères (2-5 grammes) ;
classes déséquilibrées compensées par `class_weight="balanced"`.

## Pourquoi des données françaises ?

L'application analyse des descriptions en français. Le modèle entraîné uniquement en anglais ne classait
correctement que 15 % des 122 exigences françaises (25 % en fonctionnel / non fonctionnel).
Avec le français traduit et les n-grammes de caractères, on atteint 89 % en fonctionnel / non fonctionnel
sur ces mêmes exigences, jamais vues à l'entraînement.

## Limites

- Classes déséquilibrées : 61 % de besoins fonctionnels dans Promise+, 35 exemples seulement pour FT.
- Corpus en anglais, souvent anciens ; données françaises limitées (481 exigences).
- Une seule étiquette par exigence (alors qu'une exigence peut être à la fois performance et sécurité).
- Les 12 classes fines restent difficiles en français (42 %) ; l'application s'appuie surtout sur la vue
  fonctionnel / non fonctionnel et sur les 5 catégories qui orientent l'architecture.

## Datasets d'estimation d'effort (data/raw)

| Dataset | Projets | Cible | Taille | Usage |
|---|---:|---|---|---|
| `china.arff` | 499 | `Effort` en heures-personnes | `AFP` + composantes FP (Input, Output, Enquiry, File, Interface) | **jeu principal** |
| `desharnais.csv` | 81 | `Effort` en heures-personnes | `PointsAjust` / `PointsNonAdjust` | modèle de taille + validation externe |
| `maxwell.arff` | 62 | `Effort` en heures-personnes | `Size` en points de fonction | modèle de taille + validation externe |
| `kitchenham.arff` | 145 | `Actual.effort` en heures-personnes | `Adjusted.function.points` | modèle de taille + validation externe |

Règles anti-fuite : on utilise uniquement la taille fonctionnelle et les compteurs FP disponibles avant le projet.
Sont exclus `Duration`, `N_effort`, les ratios de productivité et les estimations humaines déjà produites.

Entraînement (`python -m src.ml.train_effort`), cible `log1p(effort)`, validation croisée 5 folds :

- **modèle principal** : Random Forest sur China, features `fp_ei, fp_eo, fp_eq, fp_ilf, fp_eif, log_ufp`
  (MAE 2 527 h, erreur médiane 976 h, R² 0,33) ; Gradient Boosting et Ridge comparés ;
- **modèle de taille** : Ridge sur les 787 projets des quatre sources, feature `log_fp_size` (R² 0,52) ;
  validation externe en laissant chaque source de côté (R² 0,51 China, 0,79 Kitchenham, 0,21 Maxwell, −0,19 Desharnais).

Dans l'application (`src/ml/effort_estimator.py`), les besoins extraits par le LLM sont convertis en points de
fonction par des règles déterministes (« publier » → entrée EI, « consulter » → requête EQ, entités → fichiers
ILF, services externes → interfaces EIF), puis les deux modèles sont moyennés en espace logarithmique. La
fourchette vient des quantiles 10 % et 90 % des résidus de validation croisée.

Limites : projets PROMISE anciens et industriels, souvent bien plus gros que ceux d'ArchMind (médiane China :
1 126 points de fonction ; minimum : 50) ; conversion besoins → points de fonction approximative ; le modèle de
taille a appris sur des points de fonction ajustés et reçoit des points non ajustés. Le résultat est un ordre de
grandeur, présenté comme une fourchette.
