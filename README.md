# ArchMind AI

> **Agent intelligent d'aide à la conception d'architecture logicielle**

ArchMind AI est un projet Python qui vise à accompagner la transformation d'un cahier des charges en une proposition d'architecture logicielle. Le système est organisé en plusieurs étapes : analyse des exigences, choix architectural, sélection des composants et technologies, comparaison des solutions, validation, génération de diagrammes et production d'un rapport.

**État du dépôt fourni :** la brique d'analyse des besoins (LLM, structuration, garde-fous et clarification) est développée. Les modules de conception, d'évaluation et de génération sont présents sous forme de contrats/squelettes, mais leurs fonctions principales lèvent encore `NotImplementedError`. Le pipeline complet n'est donc pas encore opérationnel.

---

## Sommaire

- [Objectifs](#objectifs)
- [Fonctionnement général](#fonctionnement-général)
- [État d'avancement](#état-davancement)
- [Technologies](#technologies)
- [Architecture du dépôt](#architecture-du-dépôt)
- [Installation](#installation)
- [Configuration du LLM](#configuration-du-llm)
- [Lancement](#lancement)
- [Tests](#tests)
- [Contrat de données](#contrat-de-données)
- [Répartition du travail](#répartition-du-travail)
- [Git et collaboration](#git-et-collaboration)
- [Limites connues et prochaines étapes](#limites-connues-et-prochaines-étapes)
- [Sécurité](#sécurité)

## Objectifs

À partir d'une description textuelle d'un projet, ArchMind AI a pour objectif de :

1. Extraire les besoins fonctionnels, non fonctionnels et les contraintes.
2. Repérer les informations manquantes et préparer des questions de clarification.
3. Proposer un style architectural adapté : monolithe, monolithe modulaire ou microservices.
4. Identifier les composants nécessaires et leurs responsabilités.
5. Recommander des technologies et présenter des alternatives.
6. Comparer les solutions selon des critères explicites.
7. Vérifier la cohérence de l'architecture et la couverture des exigences.
8. Générer des diagrammes techniques et un rapport de conception.

## Fonctionnement général

Le flux cible est le suivant :

```mermaid
flowchart TD
    A[Description du projet] --> B[Analyse des exigences par le LLM]
    B --> C[Garde-fous et validation des exigences]
    C --> D[Détection des informations manquantes]
    D --> E[Exigences structurées]
    E --> F[Choix du style architectural]
    F --> G[Sélection des composants et technologies]
    G --> H[Comparaison des solutions]
    H --> I[Validation de cohérence]
    I --> J[Génération des diagrammes]
    J --> K[Rapport de conception]
```

Le pipeline est orchestré dans `src/pipeline.py` :

- `analyze()` : appelle l'analyseur des exigences.
- `design()` : construit l'architecture, compare les solutions et valide le modèle.
- `render()` : génère les diagrammes.
- `run_pipeline()` : enchaîne les étapes.

Dans la version du dépôt fournie, les étapes de conception, comparaison, validation et génération appellent des fonctions encore non implémentées. L'interface Streamlit affiche donc un avertissement lorsque le pipeline rencontre `NotImplementedError`.

## État d'avancement

| Module | État dans le dépôt |
|---|---|
| Configuration et service LLM | Développés |
| Analyse des besoins fonctionnels | Développée |
| Analyse des besoins non fonctionnels | Développée, avec possibilité de marquer les besoins déduits |
| Extraction des contraintes | Développée |
| Garde-fous anti-hallucination | Développés |
| Détection des informations manquantes | Développée |
| Schémas Pydantic et énumérations | Développés |
| Catalogues d'architectures, composants et technologies | Fichiers JSON présents |
| Choix du style architectural | Squelette à implémenter |
| Construction de l'architecture | Squelette à implémenter |
| Sélection des composants et relations | Squelette à implémenter |
| Comparaison des solutions | Squelette à implémenter |
| Validation de l'architecture | Squelette à implémenter |
| Diagrammes C4, UML Component et UML Sequence | Squelettes à implémenter |
| Génération du rapport Markdown/HTML | Squelette à implémenter |
| Interface Streamlit | Interface minimale présente |
| Tests unitaires de l'analyse LLM et des exigences | Présents |
| Tests de conception, comparaison, diagrammes et intégration | Fichiers présents, à compléter |

## Technologies

| Technologie / bibliothèque | Rôle |
|---|---|
| Python | Langage principal |
| Ollama | Exécution locale du modèle de langage |
| Qwen3 `1.7b` | Modèle local configuré par défaut |
| Qwen3-VL `4b` | Modèle alternatif documenté dans le projet |
| OpenAI SDK | Support d'un serveur compatible avec l'API OpenAI |
| HTTPX | Requêtes HTTP vers Ollama |
| Pydantic v2 | Modélisation et validation des données |
| Streamlit | Interface utilisateur |
| Mermaid | Format textuel prévu pour les diagrammes |
| Jinja2 | Moteur de templates HTML du rapport |
| python-dotenv | Chargement des variables d'environnement |
| Pytest | Tests automatisés |

Le modèle par défaut est `qwen3:1.7b`. Le modèle `qwen3-vl:4b` est documenté comme alternative, notamment dans `docs/llm_setup.md`. Le dépôt n'utilise pas de fonctionnalité visuelle du modèle dans le flux actuel d'analyse textuelle des exigences.

## Architecture du dépôt

```text
ArchMind-AI/
├── app.py                         # Interface Streamlit
├── config/
│   └── settings.py                # Configuration centralisée
├── docs/
│   ├── architecture.md            # Documentation d'architecture
│   ├── contracts.md               # Contrat entre les modules
│   ├── decisions.md               # Décisions d'architecture
│   └── llm_setup.md                # Installation et configuration du LLM
├── outputs/                        # Répertoire des sorties générées
├── src/
│   ├── catalog/
│   │   ├── architectures.json     # Styles architecturaux disponibles
│   │   ├── components.json        # Catalogue initial de composants
│   │   └── technologies.json      # Catalogue initial de technologies
│   ├── core/
│   │   ├── enums.py               # Énumérations partagées
│   │   ├── exceptions.py          # Exceptions du projet
│   │   └── schemas.py             # Contrat Pydantic central
│   ├── engine/
│   │   ├── architecture/
│   │   │   ├── architecture_rules.py
│   │   │   ├── architecture_engine.py
│   │   │   └── component_selector.py
│   │   └── evaluation/
│   │       ├── solution_comparator.py
│   │       └── validator.py
│   ├── generators/
│   │   ├── c4_generator.py
│   │   ├── component_generator.py
│   │   ├── sequence_generator.py
│   │   ├── report_generator.py
│   │   └── templates/
│   │       └── report.html.j2
│   ├── services/
│   │   ├── llm_service.py
│   │   ├── prompts.py
│   │   ├── requirements_analyzer.py
│   │   ├── grounding.py
│   │   └── clarification.py
│   ├── utils/
│   │   ├── file_handler.py
│   │   └── json_handler.py
│   └── pipeline.py                # Orchestration du flux
├── tests/
│   ├── fixtures/
│   │   ├── projects/               # Cahiers des charges de test
│   │   ├── analysis_cases.json
│   │   └── sample_model.json
│   ├── test_llm_service.py
│   ├── test_requirements.py
│   ├── test_requirements_live.py
│   ├── test_schemas.py
│   ├── test_architecture.py
│   ├── test_components.py
│   ├── test_comparator.py
│   ├── test_diagrams.py
│   └── test_integration.py
├── .env.example                    # Exemple de configuration
├── .gitignore
├── requirements.txt
└── README.md
```

### Rôle des principaux modules

#### `src/services/` — Analyse des exigences

- **`llm_service.py`** : communication avec le fournisseur LLM, génération JSON, validation, nouvelles tentatives et cache disque.
- **`prompts.py`** : instructions et modèle de prompt d'extraction.
- **`requirements_analyzer.py`** : transforme la sortie du LLM en `ProjectRequirements`, attribue les identifiants et applique les garde-fous.
- **`grounding.py`** : vérifie les citations, les nombres, les technologies mentionnées et les doublons.
- **`clarification.py`** : détecte les informations absentes à l'aide de règles et d'expressions régulières, puis prépare jusqu'à cinq questions.

#### `src/core/` — Modèle de données commun

- **`schemas.py`** : définit les structures Pydantic des exigences, composants, relations, décisions, comparaisons, validations et diagrammes.
- **`enums.py`** : définit les valeurs contrôlées (priorités, types de composants, styles, relations et niveaux de gravité).
- **`exceptions.py`** : centralise les exceptions métier et LLM.

#### `src/engine/` — Moteur de conception et d'évaluation

Les fonctions de choix architectural, de sélection de composants, de comparaison et de validation sont déclarées, mais restent à implémenter dans la version fournie.

#### `src/generators/` — Restitution

Les modules prévus produiront :
- un diagramme C4 Container ;
- un diagramme UML Component ;
- un diagramme UML Sequence ;
- un rapport Markdown et HTML à partir du modèle d'architecture.

Les fonctions de génération sont encore des squelettes dans cette version.

## Installation

### Prérequis

- Python 3.10 ou supérieur (Python 3.11 recommandé pour l'environnement du projet).
- `pip`.
- Ollama installé et démarré si le fournisseur choisi est Ollama.
- Le modèle configuré téléchargé localement.

### 1. Cloner le dépôt

```bash
git clone <URL_DU_DEPOT>
cd ArchMind-AI
```

### 2. Créer et activer un environnement virtuel

**Windows — PowerShell :**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Si PowerShell bloque l'activation, utiliser :

```powershell
.venv\Scripts\activate.bat
```

**Linux / macOS :**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Installer les dépendances

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Préparer les variables d'environnement

**Windows — PowerShell :**

```powershell
Copy-Item .env.example .env
```

**Linux / macOS :**

```bash
cp .env.example .env
```

Modifier `.env` uniquement si nécessaire. Ne jamais publier ce fichier ni y placer des clés personnelles dans Git.

## Configuration du LLM

### Option recommandée : Ollama

Démarrer Ollama puis télécharger le modèle par défaut :

```bash
ollama pull qwen3:1.7b
ollama list
```

Le fichier `.env.example` contient les paramètres suivants :

| Variable | Valeur par défaut | Description |
|---|---|---|
| `LLM_PROVIDER` | `ollama` | Fournisseur utilisé |
| `LLM_MODEL` | `qwen3:1.7b` | Modèle à appeler |
| `OLLAMA_HOST` | `http://localhost:11434` | Adresse du serveur Ollama |
| `LLM_THINK` | `false` | Désactive le mode Thinking |
| `LLM_NUM_CTX` | `8192` | Taille du contexte |
| `LLM_TEMPERATURE` | `0` | Température de génération |
| `LLM_SEED` | `42` | Graine de génération |
| `LLM_MAX_TOKENS` | `1600` | Limite de génération |
| `LLM_TIMEOUT` | `900` | Délai maximal en secondes |
| `LLM_MAX_RETRIES` | `2` | Nombre de nouvelles tentatives |
| `LLM_USE_JSON_SCHEMA` | `true` | Utilisation du schéma JSON |
| `LLM_CACHE` | `true` | Activation du cache disque |

Le service utilise l'API native Ollama `/api/chat`. Il transmet le schéma JSON lorsque cette option est prise en charge, désactive le mode Thinking par défaut et valide la sortie avec Pydantic. En cas de sortie invalide, il peut renvoyer le message d'erreur au modèle pour une nouvelle tentative.

### Fournisseur compatible OpenAI (optionnel)

Le projet prévoit également LM Studio ou llama.cpp via un serveur compatible OpenAI. Exemple pour LM Studio :

```env
LLM_PROVIDER=openai
LLM_BASE_URL=http://localhost:1234/v1
LLM_API_KEY=local
LLM_MODEL=<identifiant-du-modele>
```

L'identifiant exact du modèle dépend du serveur local utilisé.

## Lancement

### Vérifier la connexion au LLM

```bash
python -m src.services.llm_service
```

### Tester l'analyse des exigences sur un exemple

```bash
python -m src.services.requirements_analyzer tests/fixtures/projects/e_learning.txt
```

### Démarrer l'interface Streamlit

```bash
streamlit run app.py
```

Ouvrir ensuite l'adresse locale affichée par Streamlit dans le terminal.

**Important :** l'interface est actuellement minimale. Comme `build_architecture()`, `compare_solutions()`, `validate_model()` et les générateurs de diagrammes ne sont pas encore implémentés, le parcours complet peut afficher le message « Pipeline pas encore implémenté ». Pour tester la brique déjà développée, utiliser directement la commande d'analyse des exigences ci-dessus ou les tests unitaires.

## Tests

### Tests hors ligne

Les tests unitaires simulent les réponses du LLM. Ils ne nécessitent donc pas qu'Ollama soit lancé :

```bash
pytest
```

ou, pour une sortie plus concise :

```bash
pytest -q
```

### Tests avec le véritable LLM

Les tests d'intégration au modèle sont séparés et conditionnés par `RUN_LIVE_LLM=1`.

**Windows — PowerShell :**

```powershell
$env:RUN_LIVE_LLM = "1"
pytest tests/test_requirements_live.py -s
```

**Linux / macOS :**

```bash
RUN_LIVE_LLM=1 pytest tests/test_requirements_live.py -s
```

Ces tests nécessitent un serveur LLM accessible et le modèle configuré.

### Ce que vérifient les tests existants

- **Service LLM :** parsing JSON, nettoyage des blocs Thinking/Markdown, gestion des sorties invalides, nouvelles tentatives, cache et gestion des erreurs Ollama.
- **Analyse des exigences :** extraction, validation des preuves textuelles, rejet des hallucinations, chiffres ou technologies non justifiés, doublons, informations manquantes et couverture.
- **Schémas :** validation des structures Pydantic et des références entre composants.

Les fichiers de tests dédiés à l'architecture, aux composants, à la comparaison, aux diagrammes et à l'intégration sont présents mais ne contiennent pas encore de scénarios de test dans la version fournie.

## Contrat de données

Le contrat partagé est défini dans `src/core/schemas.py`. Le modèle central est `ArchitectureModel`.

Il regroupe notamment :

- `ProjectRequirements` : besoins fonctionnels, non fonctionnels, contraintes et questions.
- `ArchitectureStyle` : style retenu et justification.
- `ArchitectureComponent` : composants, responsabilités, technologies et exigences couvertes.
- `TechnologyRecommendation` : technologie recommandée et alternatives.
- `ComponentRelationship` : liens entre composants.
- `ArchitectureDecision` : décisions et justifications.
- `SolutionComparison` : comparaison et recommandation.
- `ValidationReport` : validité et problèmes détectés.
- `ArchitectureDiagrams` : code Mermaid des diagrammes.

Conventions importantes :

- Les exigences fonctionnelles utilisent des identifiants `FR-xx`.
- Les exigences non fonctionnelles utilisent `NFR-xx`.
- Les contraintes utilisent `C-xx`.
- `satisfies` et `related_requirements` référencent les identifiants des exigences.
- `source` et `target` d'une relation référencent les identifiants des composants.
- Un besoin non fonctionnel déduit est préfixé par `[Déduit]` et ne reçoit pas la priorité `must`.
- La clarification est déterministe et prépare au maximum cinq questions.
- Pour intégrer les réponses, l'analyseur peut être rappelé avec `analyze_requirements(description, answers={question: réponse})`.

Un exemple de modèle complet est disponible dans `tests/fixtures/sample_model.json`. Les règles d'échange entre les modules sont décrites dans `docs/contracts.md`.

## Répartition du travail

La répartition déclarée dans le README initial du dépôt est la suivante :

| Responsable | Périmètre |
|---|---|
| Membre 1 | `src/services/` |
| Membre 2 | `src/core/`, `src/engine/architecture/`, `src/catalog/`, `src/generators/component_generator.py` |
| Membre 3 | `src/engine/evaluation/`, `src/generators/` (C4, Sequence, Report et templates), `app.py` |
| Partagé | `src/pipeline.py`, `docs/contracts.md`, `tests/fixtures/` (modifications par pull request et relecture) |

## Git et collaboration

Les règles de collaboration définies dans le dépôt :

- Créer des branches de fonctionnalité préfixées `m1/`, `m2/` ou `m3/`.
- Fusionner régulièrement sur `main` après revue.
- Toute modification de `src/core/schemas.py` doit être annoncée à l'équipe, car ce fichier constitue le contrat entre les modules.
- Utiliser `tests/fixtures/sample_model.json` pour travailler sur les générateurs en attendant l'intégration des autres modules.
- Modifier en priorité les fichiers de son périmètre ; proposer une pull request pour les fichiers partagés.

Exemple de commandes :

```bash
git checkout -b m1/nom-de-la-fonctionnalite
git add .
git commit -m "feat: description de la fonctionnalite"
git push -u origin m1/nom-de-la-fonctionnalite
```

## Limites connues et prochaines étapes

Pour obtenir une application complète, les travaux suivants restent nécessaires :

1. Implémenter les règles de choix du style architectural.
2. Construire le modèle d'architecture à partir des exigences.
3. Sélectionner les composants, leurs technologies et leurs relations.
4. Comparer les styles et technologies avec des critères pondérés et justifiés.
5. Vérifier la couverture des exigences, les références et la cohérence globale.
6. Générer les diagrammes C4 Container, UML Component et UML Sequence.
7. Générer les rapports Markdown et HTML.
8. Compléter l'interface Streamlit pour afficher les questions, les résultats, les comparaisons, les diagrammes et les rapports.
9. Ajouter des tests unitaires pour chaque module et des tests de bout en bout.
10. Mettre à jour la documentation d'architecture et les décisions techniques.

## Sécurité

- Ne jamais versionner `.env`, les clés API ou les secrets.
- Le fichier `.env` est ignoré par Git ; utiliser `.env.example` pour documenter les variables nécessaires.
- Ne pas soumettre de données confidentielles ou personnelles dans les descriptions de projet utilisées pour les tests ou les démonstrations.
- Vérifier les sorties générées avant de les considérer comme des décisions d'architecture validées.
- Une recommandation produite par le système doit rester une aide à la décision et être revue par un architecte ou l'équipe technique.

---
