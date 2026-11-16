# ArchMind AI

Agent intelligent d'aide à la conception d'architecture logicielle.

## Installation
```bash
python -m venv .venv && source .venv/bin/activate   # Windows : .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env   # puis renseigner GEMINI_API_KEY
streamlit run app.py
pytest
```

## Propriété des fichiers (ne modifier que les siens, sinon pull request)

| Zone | Propriétaire |
|------|--------------|
| `src/services/` | Membre 1 |
| `src/core/`, `src/engine/architecture/`, `src/catalog/`, `src/generators/component_generator.py` | Membre 2 |
| `src/engine/evaluation/`, `src/generators/` (c4, sequence, report, templates), `app.py` | Membre 3 |
| `src/pipeline.py`, `docs/contracts.md`, `tests/fixtures/` | Partagé (PR + 1 relecture) |

## Règles Git
- Branches : `m1/...`, `m2/...`, `m3/...` ; merge sur `main` chaque jour.
- `schemas.py` est le contrat : toute modification est annoncée à l'équipe.
- Développer avec `tests/fixtures/sample_model.json` en attendant les autres modules.
