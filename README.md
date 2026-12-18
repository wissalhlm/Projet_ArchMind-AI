# ArchMind AI

Agent intelligent d'aide à la conception d'architecture logicielle.

À partir d'une description de projet en langage naturel, ArchMind AI :
1. extrait les besoins fonctionnels, non fonctionnels et les contraintes (LLM local Qwen via Ollama, avec garde-fous anti-hallucination) ;
2. fait vérifier chaque besoin par un **classifieur de Machine Learning** entraîné sur des exigences réelles annotées (PROMISE, Promise+) ;
3. propose un style architectural (monolithe, modular monolith, microservices) par règles pondérées, choisit les composants et les technologies dans un catalogue contrôlé ;
4. compare les solutions selon des critères pondérés (coût, complexité, scalabilité, maintenabilité, disponibilité) et vérifie la cohérence du modèle ;
5. génère les diagrammes **C4 Container**, **UML Component** et **UML Sequence** (Mermaid), en nombre demandé (« 3 diagrammes de séquence ») et à partir des scénarios explicitement décrits dans la demande (acteurs, fragments `alt`/`opt` pour les cas d'erreur), puis un rapport Markdown.

## Installation
```bash
python -m venv .venv
# Windows : .venv\Scripts\activate      Linux / Mac : source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env                  # Linux / Mac : cp .env.example .env
ollama pull qwen3:1.7b                 # LLM local (voir docs/llm_setup.md)
streamlit run app.py
pytest
```

Les modèles ML entraînés sont fournis dans `models/`. Si le chargement affiche un avertissement de version
de scikit-learn, ou si l'onglet « Modèle ML » indique que le modèle est indisponible, réentraînez-le (environ 1 minute) :
```bash
python -m src.ml.train --skip-baseline
```

> **Important** : lancez toujours l'application et les tests avec le Python du `.venv`
> (`.venv\Scripts\python.exe`), pas le Python système — les versions de scikit-learn
> doivent correspondre à celles des modèles picklés.

## Estimation de l'effort

Un second modèle ML, de **régression**, estime l'effort de développement en heures-personnes. Il est entraîné
sur des projets réels du dépôt PROMISE (China, Desharnais, Maxwell, Kitchenham) :

```powershell
.venv\Scripts\python.exe -m src.ml.train_effort   # entraîne et évalue -> models/, reports/ml/effort_report.md
```

Les besoins extraits sont convertis en points de fonction, puis le modèle renvoie une fourchette
(onglet Architecture et rapport). Détails et limites : `docs/ml_dataset.md`.

## Modèles publics (Hugging Face)

Les deux modèles ML sont publiés ouvertement avec leurs métriques, données d'entraînement et limites
documentées (model cards) :

- [WissalHalimi/archmind-classifier](https://huggingface.co/WissalHalimi/archmind-classifier) — classifieur d'exigences (SVM + TF-IDF)
- [WissalHalimi/archmind-effort](https://huggingface.co/WissalHalimi/archmind-effort) — estimateur d'effort (régression sur points de fonction)
- [WissalHalimi/archmind-datasets](https://huggingface.co/datasets/WissalHalimi/archmind-datasets) — jeux de données d'entraînement harmonisés (parquet, dataset card)

Téléchargement et chargement :

```python
from huggingface_hub import hf_hub_download
import joblib

path = hf_hub_download("WissalHalimi/archmind-classifier", "classifier_svm.joblib")
clf = joblib.load(path)
```

## Suivi d'expériences MLflow (optionnel)

Si `mlflow` est installé, les scripts d'entraînement enregistrent automatiquement leurs runs dans
`mlflow.db` (SQLite local, aucun serveur requis) :

```bash
pip install mlflow          # optionnel — tout fonctionne sans
python -m src.ml.train            # run « classifier_exigences »
python -m src.ml.train_effort     # runs « effort_detailed_fp » et « effort_size_multisource »
mlflow ui                         # comparaison visuelle des expériences
```

Le tracking URI est fixé dans `src/ml/tracking.py` (`sqlite:///<projet>/mlflow.db`). Pour ouvrir
l'interface sur cette base depuis la racine du projet :

```powershell
python -m mlflow ui --backend-store-uri "sqlite:///$PWD/mlflow.db"
```

(`python -m mlflow` est utilisé plutôt que `mlflow ui` car Windows peut bloquer
l'exécutable `mlflow.exe` fraîchement installé — Smart App Control.)

Pour désactiver : `ARCHMIND_MLFLOW=0` dans `.env`. Le module `src/ml/tracking.py` est un no-op
silencieux si mlflow est absent ou en cas d'erreur — il ne peut pas faire échouer un entraînement.

## Distribution en package (wheel, optionnel)

Le projet peut être construit en wheel pour distribuer les modules Python comme bibliothèque :

```bash
pip install build
python -m build          # produit dist/archmind_ai-*.whl (et .tar.gz)
```

`pyproject.toml` déclare les dépendances et l'extra `mlflow` (`pip install archmind-ai[mlflow]`).
Note : le wheel contient le code ; les données (`data/`), modèles (`models/`) et le catalogue
(`src/catalog/*.json`) restent des assets du répertoire projet — voir `config/settings.py`.

## Docker

L'application et le LLM local se lancent ensemble, sans installer Python :

```bash
docker compose up --build            # 1er lancement : télécharge le modèle Ollama (plusieurs minutes)
```

Puis ouvrir http://localhost:8501. Le modèle et le mode d'affichage se choisissent dans un fichier `.env`
placé à côté de `docker-compose.yml` :

```
LLM_MODEL=qwen3-vl:4b-instruct
ARCHMIND_MODE=dev
```

| Commande | Rôle |
|---|---|
| `docker compose up --build` | Application (port 8501) + Ollama (port 11434) ; le modèle est téléchargé une seule fois (volume `ollama_data`) |
| `docker compose --profile train run --rm train` | Réentraîne le classifieur et l'estimateur d'effort, runs enregistrés dans `mlflow.db` |
| `docker compose --profile mlflow up mlflow` | Interface MLflow sur http://localhost:5000 |
| `docker compose down` | Arrête tout (les modèles Ollama téléchargés sont conservés) |

Ollama déjà installé sur la machine ? Lancer seulement l'image de l'application en la pointant vers l'hôte :

```bash
docker build -t archmind-ai .
docker run -p 8501:8501 -e OLLAMA_HOST=http://host.docker.internal:11434 \
           -e LLM_MODEL=qwen3-vl:4b-instruct archmind-ai
```

L'image (`Dockerfile`) part de `python:3.11-slim`, tourne avec un utilisateur sans privilèges et expose
un contrôle de santé (`/_stcore/health`). Les tests, `.env`, `.venv`, `.cache`, `mlruns` et `mlflow.db`
n'y entrent jamais (`.dockerignore`).

## Intégration continue (GitHub Actions)

`.github/workflows/ci.yml` s'exécute à chaque push et pull request :

| Job | Vérifie |
|---|---|
| **Tests** (Python 3.11 et 3.12) | Les modèles livrés se chargent, puis toute la suite `pytest` (les tests qui demandent Ollama sont ignorés) |
| **Entraînement ML + MLflow** | Réentraîne les deux modèles, contrôle que les runs MLflow existent et que les scores restent au niveau attendu (F/NF ≥ 0,85, R² effort ≥ 0,20) ; publie `mlflow.db` et les métriques |
| **Paquet (wheel)** | Construit le wheel et l'installe dans un environnement vierge |
| **Image Docker** | Valide `docker-compose.yml`, construit l'image, démarre le conteneur et attend la réponse de `/_stcore/health` |

Le résultat s'affiche dans l'onglet **Actions** du dépôt GitHub, et à côté de chaque commit (✓ ou ✗).

## Modes d'affichage de l'interface

L'interface a deux modes, choisis par la variable `ARCHMIND_MODE` du fichier `.env` :

- `client` (par défaut) : la version livrée au client, sans détail technique (nom du modèle,
  onglet ML, code Mermaid, temps de calcul, points de fonction) ;
- `dev` : la version complète, pour l'équipe et la soutenance.

Le thème de l'interface est défini dans `.streamlit/config.toml`.

## Diagrammes de séquence

Le pipeline propose trois niveaux de génération, par ordre de priorité :

1. **Scénarios décrits dans la demande** : si la description détaille des scénarios
   (« Scénario 1 : passer une commande… »), le LLM les structure
   (`src/services/scenario_extractor.py`) et le générateur les rend fidèlement —
   acteurs humains (`actor Client`, `actor Livreur`…), messages sur les vrais
   composants du modèle (résolution par synonymes FR/EN), fragments `alt`/`opt`/`else`/`end`.
2. **Chemins d'interactions réels** : les plus longues chaînes de relations du
   grapde de composants (frontend → backend → db…).
3. **Scénarios par besoin** : un diagramme centré sur chaque besoin couvert.

Le nombre de diagrammes est détecté dans la description (« deux diagrammes UML de
séquence », « 3 séquences »…) ou déduit du nombre de scénarios trouvés (défaut : 1,
maximum : 10). Sans scénario décrit ni LLM disponible, les diagrammes génériques
sont produits — l'application reste fonctionnelle.

Le diagramme **C4 Container** représente uniquement les données réelles du modèle :
frontière « système logiciel » nommée d'après le projet, stéréotypes `«conteneur»`,
`«composant»` (modules métier nichés dans le backend) et `«système externe»`,
relations réelles libellées (type + protocole), flèches pointillées pour
l'asynchrone — aucune relation inventée.

## Module de Machine Learning
| Commande | Rôle |
|---|---|
| `python -m src.ml.prepare_data` | `data/raw` → `data/processed` (parsing, harmonisation des classes, dédoublonnage) |
| `python -m src.ml.train` | comparaison des modèles (CV 10 folds) + entraînement du modèle déployé → `models/`, `reports/ml/` |
| `python -m src.ml.train_effort` | entraînement de l'estimateur d'effort → `models/`, `reports/ml/effort_report.md` |
| `python -m src.ml.classifier "Le système doit répondre en moins de 2 secondes"` | classer une ou plusieurs exigences |

Résultats (détails : `reports/ml/rapport_entrainement.md`, dataset : `docs/ml_dataset.md`) :

| Évaluation | Fonctionnel / non fonctionnel | 5 catégories projet | 12 classes |
|---|---|---|---|
| Anglais, Promise+, SVM linéaire, CV 10 folds | 0,888 | – | 0,817 |
| Français, validation croisée 5 folds | 0,902 | 0,721 | 0,418 |
| Français, test strict (122 exigences jamais vues) | 0,893 | 0,664 | 0,352 |

## Structure
```
app.py                      interface Streamlit
src/pipeline.py             orchestration : analyze -> design -> render
src/services/               analyse des besoins par LLM (Membre 1)
                             + scenario_extractor.py (scénarios de séquence)
src/ml/                     classification ML des exigences + estimation d'effort
src/core/                   contrat de données (schemas.py, enums.py)
src/engine/architecture/    choix du style, composants, technologies (Membre 2)
src/engine/evaluation/      comparaison et validation (Membre 3)
src/generators/             diagrammes Mermaid et rapport
src/catalog/                catalogue contrôlé (styles, composants, technologies)
data/                       jeux de données (bruts, prétraités, français)
models/                     modèles entraînés + métriques
reports/ml/                 rapport d'entraînement, matrices de confusion
tests/                      tests automatisés (pytest)
Dockerfile, docker-compose.yml, .dockerignore   conteneurisation (app + Ollama + MLflow)
.github/workflows/ci.yml    intégration continue (tests, ML/MLflow, wheel, Docker)
pyproject.toml              paquet Python (wheel)
model_card_*.md, publish_cards.py   model cards Hugging Face
```

## Propriété des fichiers (ne modifier que les siens, sinon pull request)

| Zone | Propriétaire |
|------|--------------|
| `src/services/`, `src/ml/classifier.py` | Membre 1 |
| `src/core/`, `src/engine/architecture/`, `src/catalog/`, `src/generators/component_generator.py`, `data/`, `src/ml/` (données, taxonomie) | Membre 2 |
| `src/engine/evaluation/`, `src/generators/` (c4, sequence, report, templates), `app.py`, `src/ml/train.py`, `models/`, `reports/` | Membre 3 |
| `src/pipeline.py`, `docs/contracts.md`, `tests/fixtures/`, `tests/test_integration.py`, `requirements.txt`, `README.md` | Partagé (PR + 1 relecture) |

## Règles Git
- Branches : `m1/...`, `m2/...`, `m3/...` ; merge sur `main` chaque jour.
- `schemas.py` est le contrat : toute modification est annoncée à l'équipe.
- Développer avec `tests/fixtures/sample_model.json` en attendant les autres modules.
