# Rapport d'entraînement — estimation d'effort (2026-12-18)

Cible : effort réel en **heures-personnes**. Modélisation en `log1p(effort)`.

## 1. Modèle principal : China + composantes de points de fonction

- Lignes : 499
- Features : `fp_ei, fp_eo, fp_eq, fp_ilf, fp_eif, log_ufp`
- Modèle retenu : **random_forest**
- Validation croisée 5 folds : MAE 2527 h | RMSE 5300 h | MAPE 115.3% | R² 0.330

| Modèle testé | MAE (h) | MAPE | R² |
|---|---:|---:|---:|
| random_forest | 2527.47 | 115.34% | 0.33 |
| hist_gradient_boosting | 2760.42 | 129.51% | 0.276 |
| ridge_log | 2695.3 | 109.45% | 0.095 |

## 2. Validation externe : modèle taille-seule multi-sources

- Lignes : 787
- Features : `log_fp_size`
- Modèle retenu : **ridge_log**
- Validation croisée 5 folds : MAE 2431 h | RMSE 5157 h | MAPE 98.4% | R² 0.521

| Source laissée de côté | n | MAE (h) | MAPE | R² |
|---|---:|---:|---:|---:|
| china | 499 | 2346.86 | 129.13% | 0.509 |
| desharnais | 81 | 3189.71 | 57.5% | -0.188 |
| kitchenham | 145 | 1576.92 | 109.2% | 0.786 |
| maxwell | 62 | 4736.7 | 43.11% | 0.208 |

## Limites

- Les datasets PROMISE sont anciens et industriels ; les projets ArchMind AI sont souvent plus petits.
- La traduction besoins -> points de fonction est approximative : la sortie doit être présentée comme une fourchette, pas comme une durée garantie.
- `Duration`, productivités et estimations humaines existantes ont été exclues pour éviter les fuites.
