# ArchMind AI — Rapport de projet

**Agent intelligent d'aide à la conception d'architecture logicielle**

*Projet académique — équipe de 3 membres + intégration partagée*
*Version : 1.0 — Décembre 2026*

---

## Table des matières

1. Résumé exécutif
2. Introduction et contexte
3. Problématique et objectifs
4. État de l'art et positionnement
5. Architecture générale du système
6. Module 1 — Extraction des besoins par LLM (Membre 1)
7. Module ML — Classification des exigences
8. Module 2 — Moteur d'architecture (Membre 2)
9. Module 3 — Comparaison, validation et génération (Membre 3)
10. Contrat de données et architecture logicielle interne
11. Interface utilisateur
12. Évaluation expérimentale du modèle ML
13. Tests et qualité logicielle
14. Choix technologiques et justifications
15. Organisation du travail et gestion de version
16. Limites et perspectives
17. Conclusion
18. Annexes

---

## 1. Résumé exécutif

ArchMind AI est un agent conversationnel qui transforme une **description de projet en langage naturel** (notamment en français) en une **proposition d'architecture logicielle complète et traçable** : besoins extraits, style architectural justifié, composants et technologies choisis dans un catalogue contrôlé, comparaison chiffrée des alternatives, validation de cohérence, et diagrammes C4/UML générés automatiquement.

Le projet se distingue par trois apports :

1. **Un classifieur ML de second avis** : chaque besoin extrait par le LLM est revérifié par un modèle entraîné sur 5 162 exigences réelles annotées (PROMISE, Promise+, NICE, DCAI24), avec alertes explicites en cas de désaccord.
2. **Une décision architecturale explicable** : le choix du style (monolithe / modular monolith / microservices) résulte de 10 règles pondérées traçables, puis d'une comparaison multicritère dont les poids s'adaptent au projet — y compris via les détections du modèle ML.
3. **Une validation automatique** du modèle produit (cohérence structurelle, couverture des besoins prioritaires, alertes ML).

L'interface Streamlit permet une utilisation complète sans installation complexe, le LLM étant **local via Ollama** (Qwen3-VL 4B), ce qui garantit confidentialité et absence de coût API.

---

## 2. Introduction et contexte

### 2.1 Le problème

La conception d'une architecture logicielle est une activité critique qui repose sur une lecture fine des besoins. En pratique :

- les cahiers des charges sont rédigés en langage naturel, souvent incomplet ou ambigu ;
- la distinction entre besoin **fonctionnel** et **non fonctionnel** est source majeure d'erreurs ;
- le choix d'un style architectural (monolithe, microservices…) est rarement justifié de façon rigoureuse ;
- les outils existants (diagrammes, générateurs de code) partent du principe que l'architecture est **déjà décidée**.

### 2.2 La solution proposée

ArchMind AI automatise la chaîne complète :

```
Description en langage naturel
        │
        ▼
[1] Extraction des besoins (LLM local + garde-fous)
        │
        ▼
[2] Second avis ML sur chaque besoin (classifieur PROMISE)
        │
        ▼
[3] Choix du style + composants + technologies (règles + catalogue)
        │
        ▼
[4] Comparaison pondérée + validation de cohérence
        │
        ▼
[5] Diagrammes Mermaid (C4, UML Component, UML Sequence) + rapport
```

### 2.3 Public cible

- étudiants et juniors architectes souhaitant une première proposition argumentée ;
- chefs de projet en phase de cadrage (cadrage rapide d'un MVP) ;
- enseignants, pour illustrer le passage besoins → architecture.

---

## 3. Problématique et objectifs

### 3.1 Problématique

> *Comment assister un non-spécialiste (ou un spécialiste pressé) dans la production d'une architecture logicielle cohérente, justifiée et vérifiable, à partir d'une simple description textuelle du projet, sans hallucination et sans service externe payant ?*

### 3.2 Objectifs

| # | Objectif | Réalisation |
|---|----------|------------|
| O1 | Extraire besoins fonctionnels, non fonctionnels et contraintes depuis du texte libre en français | `src/services/requirements_analyzer.py` (LLM Qwen via Ollama) |
| O2 | Fiabiliser l'extraction par un second avis statistique | `src/ml/classifier.py` (SVM + régression logistique) |
| O3 | Choisir un style architectural de façon **explicable** | `architecture_rules.py` : 10 règles, chaque décision traçable à une exigence (FR-xx/C-xx) |
| O4 | Comparer objectivement les alternatives | `solution_comparator.py` : grille 3 styles × 5 critères, poids adaptatifs |
| O5 | Détecter les incohérences avant présentation | `validator.py` : erreurs / avertissements / infos |
| O6 | Produire des livrables exploitables | diagrammes Mermaid + rapport Markdown + interface web |

### 3.3 Exigences non fonctionnelles du projet lui-même

- **Confidentialité** : aucun appel à une API cloud → LLM local (Ollama) ;
- **Robustesse** : le système fonctionne même si le ML ou le LLM est indisponible (dégradation gracieuse) ;
- **Testabilité** : 221 tests automatisés, dont tests d'intégration avec fixture ;
- **Maintenabilité** : contrat de données unique (`schemas.py`), code organisé par responsabilité.

---

## 4. État de l'art et positionnement

| Approche existante | Limite | Apport ArchMind |
|---|---|---|
| Générateurs de diagrammes (draw.io, PlantUML) | exigent une architecture déjà définie | génère les diagrammes **à partir** des besoins |
| LLM seuls pour concevoir | hallucinations, non vérifiables | double validation ML + règles + validateur |
| Classifieurs de exigences (PROMISE…) | restent des outils de recherche | intégrés comme **outil de second avis** dans un agent complet |
| Outils CASE (Enterprise Architect…) | lourds, manuels, coûteux | pipeline automatisé, interface web légère |

**Verrous scientifiques du projet** : hybridation LLM × ML symbolique pour la fiabilité ; explicabilité des décisions (chaque règle et chaque poids est justifié) ; gestion de la langue française (problème peu traité dans la littérature des exigences).

---

## 5. Architecture générale du système

### 5.1 Vue d'ensemble

```
┌────────────────────────────────────────────────────────────┐
│                     app.py (Streamlit)                      │
│   Interface : saisie, clarification, visualisation, export   │
└──────────────────────────┬─────────────────────────────────┘
                           │ run_pipeline(description, answers)
                           ▼
┌────────────────────────────────────────────────────────────┐
│                  src/pipeline.py (orchestrateur)            │
│   analyze() → design() → render()                           │
└──────┬──────────────────┬──────────────────┬───────────────┘
       ▼                  ▼                  ▼
  services/           engine/             generators/
  (Membre 1)    architecture/ (M2)   evaluation/ (M3)
  LLM + ML            règles +        comparateur +
  second avis         catalogue       validateur
       │                  │                  │
       ▼                  ▼                  ▼
   Ollama/Qwen      catalog/*.json      Mermaid + rapport
   src/ml/          schemas.py (contrat central)
```

### 5.2 Découpage en couches

| Couche | Fichiers | Responsabilité |
|---|---|---|
| Présentation | `app.py` | aucune logique métier, appels au pipeline uniquement |
| Orchestration | `src/pipeline.py` | enchaînement analyze → design → render |
| Domaine | `src/core/` | contrat Pydantic (`schemas.py`), énumérations |
| Services | `src/services/` | appels LLM, prompts, clarification, grounding |
| ML | `src/ml/` | données, taxonomie, classification, entraînement |
| Moteurs | `src/engine/` | règles d'architecture, comparaison, validation |
| Génération | `src/generators/` | diagrammes Mermaid, rapport |
| Catalogue | `src/catalog/` | styles, composants, technologies autorisés |

---

## 6. Module 1 — Extraction des besoins par LLM

### 6.1 Fonctionnement

`src/services/requirements_analyzer.py` envoie la description du projet à un **LLM local** (Qwen3-VL 4B via Ollama, endpoint OpenAI-compatible). Le LLM produit un JSON structuré conforme au contrat :

- `ProjectRequirements` : nom, résumé, `functional[]`, `non_functional[]`, `constraints[]`, `missing_info[]`, `questions[]`, `ml_classification[]`.

### 6.2 Garde-fous anti-hallucination

- **Schémas stricts Pydantic** : toute sortie hors contrat est rejetée ;
- **Grounding** (`grounding.py`) : chaque besoin extrait doit pouvoir être rattaché à un extrait du texte source — une invention est supprimée ;
- **Clarification** (`clarification.py`) : si des informations critiques manquent (équipe, volumétrie, budget, délai), le système pose des questions ciblées avant de concevoir ;
- **Second avis ML** : voir §7 ;
- **Robustesse** : si Ollama est arrêté, l'analyse échoue proprement avec message explicite ; les tests « live » (5 skipped) couvrent ce chemin.

### 6.3 Priorités

Les besoins utilisent la méthode **MoSCoW** (`must / should / could / wont`), énumération `Priority` du contrat — ce qui permet au validateur de signaler les `must` non couverts par un composant.

---

## 7. Module ML — Classification des exigences

### 7.1 Le classifieur comme « outil » de l'agent

Le classifieur n'est **pas** une fin en soi : c'est un outil de vérification branché sur le pipeline. Pour chaque besoin extrait par le LLM, `classify_requirements()` produit un `RequirementClassification` :

```python
requirement_id, text, ml_label, ml_label_name,
ml_functional, confidence, top3, agrees_with_llm, alert
```

**Principe de confrontation** (`_compare`) :

- désaccord sur le type fonctionnel/non fonctionnel → alerte seulement si le modèle est sûr (confiance ≥ 60 % **et** les deux modèles SVM + logistique d'accord) ;
- désaccord sur la catégorie NFR → idem, avec asymétrie volontaire : le modèle a tendance à voir du « fonctionnel » (61 % du corpus l'est), on ne s'en sert que pour repérer un NFR caché parmi les FR ;
- philosophie affichée : **« ML = perception, LLM = raisonnement, l'humain arbitre »**.

### 7.2 Les deux modèles en production

| Rôle | Modèle | Fichier |
|---|---|---|
| Classe prédite (12 classes) | SVM à noyau linéaire, TF-IDF mots (1-2g) + caractères (2-5g) | `models/classifier_svm.joblib` |
| Probabilités / confiance | Régression logistique (même vectorisation) | `models/classifier_logreg.joblib` |

L'accord entre les deux modèles sert de **détecteur d'incertitude** : s'ils divergent, la confiance affichée est relativisée.

### 7.3 Taxonomie

12 classes PROMISE : `F` fonctionnelle ; `A` disponibilité ; `FT` tolérance aux pannes ; `L` légale ; `LF` apparence ; `MN` maintenabilité ; `O` opérationnelle ; `PE` performance ; `PO` portabilité ; `SC` scalabilité ; `SE` sécurité ; `US` utilisabilité.

`src/ml/taxonomy.py` fait le pont vers les 8 catégories du contrat (`NonFunctionalCategory`) — par exemple `PE → performance`, `A et FT → availability`. C'est cette table qui permet au comparateur de pondérer les critères selon ce que le ML a détecté.

---

## 8. Module 2 — Moteur d'architecture

### 8.1 Choix du style : règles pondérées explicables

`architecture_rules.py` fonctionne en deux temps :

**1. `extract_context()`** déduit du texte des signaux normalisés (minuscules, sans accents) :

| Signal | Sources | Valeurs |
|---|---|---|
| `team` | contraintes `TEAM` + mots-clés | small (≤3 pers.) / medium (≤8) / large |
| `scale` | contraintes `VOLUME` + volumétrie | small (<1k) / medium (<100k) / large |
| `budget` | contraintes `BUDGET` | low / high |
| `deadline_weeks` | contraintes `DEADLINE` (jours/mois convertis) | float |
| `regulated` | contraintes `REGULATORY` + mots-clés (banque, santé…) | bool |

**2. Dix règles** attribuent des deltas de points à chaque style, **avec une raison et les IDs des exigences responsables** :

| Règle | Effet typique |
|---|---|
| `rule_team` | petite équipe → monolithe +10 ; grande → microservices +15 |
| `rule_scale` | forte volumétrie → microservices +20, monolithe −15 |
| `rule_budget` | budget limité → monolithe +10, microservices −15 |
| `rule_deadline` | ≤8 sem. → monolithe +10 ; ≥26 sem. → microservices +5 |
| `rule_scalability` / `rule_availability` | NFR MUST concernés → bonus style distribué |
| `rule_maintainability` | → modular monolith +8 |
| `rule_functional_scope` | ≤3 FR → monolithe ; ≥8 FR → découpage |
| `rule_regulated` | domaine réglementé → modular monolith +6 (isoler les données sensibles) |
| `rule_missing_info` | ≥2 infos manquantes → style réversible |

Le score final = score de base du catalogue + Σ deltas. Chaque décision est donc **traçable à une exigence** — critère d'explicabilité central du projet.

### 8.2 Catalogue contrôlé

`src/catalog/*.json` limite les choix à des technologies connues (styles, composants, technologies) : le système ne peut pas « inventer » une technologie hors catalogue, ce qui garantit la cohérence et la crédibilité des recommandations. `component_selector.py` associe chaque catégorie de NFR à un composant (front, auth, BDD, cache, broker…).

---

## 9. Module 3 — Comparaison, validation et génération

### 9.1 Comparaison multicritère (`solution_comparator.py`)

**Grille de notation** : 3 styles × 5 critères (Coût, Complexité, Scalabilité, Maintenabilité, Disponibilité), notes 1–5 justifiées (ex. microservices : coût 2 « plusieurs services, réseau et supervision », scalabilité 5).

**Poids adaptatifs** (`criterion_weights`) — chaque bump est justifié par une raison affichée :

- contraintes : budget low → Coût +2 ; petite équipe → Complexité +2 ; délai ≤8 sem. → Complexité +1 ; volumétrie large → Scalabilité +2 ; réglementé → Maintenabilité +1 ;
- NFR : `SCALABILITY` MUST → Scalabilité +1,5 ; `AVAILABILITY` → Disponibilité +1 à 1,5 ; etc.
- **ML** : les classes `SC/PE` et `A/FT` détectées par le classifieur et non déjà catégorisées par le LLM ajoutent jusqu'à +0,5 par critère — la classification ML **influence quantitativement la décision d'architecture**, sans double comptage.

**Départage** : à égalité de score, l'ordre du moteur de règles tranche ; si le comparateur diverge du moteur, la divergence est explicitement signalée dans la rationale (« le choix final revient à l'équipe »). Sur les projets de test, accord avec le moteur dans 5 cas sur 6.

### 9.2 Validation (`validator.py`)

| Sévérité | Exemples de contrôles |
|---|---|
| **ERROR** (modèle invalide) | style absent, IDs de composants dupliqués, relation référençant un composant inconnu, `satisfies` pointant vers un besoin inexistant, technologie orpheline |
| **WARNING** | besoin `MUST` non couvert par un composant ; composant isolé ; frontend accédant directement à la BDD ; **chaque alerte du modèle ML** est remontée ici |
| **INFO** | hypothèses dues aux `missing_info` |

`is_valid = aucune ERROR`. Le rapport est inclus dans le modèle et affiché dans l'UI.

### 9.3 Génération (`src/generators/`)

- `c4_generator.py` → diagramme **C4 niveau Container** (Mermaid) ;
- `component_generator.py` → **UML Component** ;
- `sequence_generator.py` → **UML Sequence** (scénario de connexion) ;
- `report_generator.py` → **rapport Markdown** enrichi : besoins, classification ML, tableau de comparaison pondéré, décisions, validation, code des diagrammes.

Sortie : `ArchitectureModel` complet, sérialisable, affiché dans Streamlit et exportable.

---

## 10. Contrat de données

`src/core/schemas.py` (Pydantic v2) est **le contrat unique** entre les trois membres — toute modification passe par PR validée par l'équipe. Hiérarchie :

```
ArchitectureModel
├── requirements : ProjectRequirements
│   ├── functional[], non_functional[], constraints[]
│   ├── missing_info[], questions[]
│   └── ml_classification[] : RequirementClassification
├── style : ArchitectureStyle
├── components[], technologies[], relationships[], decisions[]
├── comparisons[] : SolutionComparison (OptionEvaluation → CriterionScore)
├── validation : ValidationReport (issues → ValidationIssue)
└── diagrams : ArchitectureDiagrams (3 codes Mermaid)
```

Règle d'équipe : on peut **ajouter** des valeurs d'énumération, jamais en supprimer — garantit la compatibilité ascendante des fixtures et des tests.

---

## 11. Interface utilisateur

`app.py` (Streamlit) expose les onglets :

1. **Analyse** : saisie de la description, questions de clarification, résultats (besoins + second avis ML) ;
2. **Architecture** : style, justification, règles déclenchées, composants, technologies ;
3. **Comparaison** : tableau des scores pondérés, poids et raisons, recommandation ;
4. **Validation** : erreurs / avertissements / infos ;
5. **Diagrammes & rapport** : rendu Mermaid + export ;
6. **Modèle ML** : statut du classifieur, métriques, test en direct.

---

## 12. Évaluation expérimentale du modèle ML

### 12.1 Données

| Source | Exigences | Rôle |
|---|---|---|
| Promise+ (Zenodo, CC-BY 4.0) | 3 677 | jeu principal (anglais) |
| PROMISE NFR (CC-BY-SA 3.0) | 625 | complément |
| NICE multi-label (ICSE 2025) | 609 | complément |
| DCAI24 (CC-BY 4.0) | 3 361 | complément |
| **Fusion dédoublonnée** | **5 162** | `requirements_all.csv` |
| Français rédigé à la main | 122 | **test strict** (jamais entraîné) |
| Français traduit (assisté IA, relu) | 359 | enrichissement (poids ×3) |

Total entraînement final : **4 876 exemples**. Vectorisation TF-IDF mots + caractères ; `class_weight="balanced"`.

### 12.2 Résultats

| Évaluation | F/NF | 5 catégories | 12 classes |
|---|---|---|---|
| Anglais Promise+, SVM, CV 10 folds | **0,888** | – | **0,817** |
| Français, CV 5 folds | 0,902 | 0,721 | 0,418 |
| Français, **test strict** (122 jamais vues) | **0,893** | 0,664 | 0,352 |
| Modèle anglais seul, sur français (baseline) | 0,254 | – | 0,148 |

**Lecture** : pour l'usage réel de l'agent — distinguer fonctionnel/non fonctionnel et orienter l'architecture — le modèle est fiable (≈89 %). Les 12 classes fines restent difficiles en français (35 %), ce qui est cohérent avec la littérature ; l'application s'appuie donc sur la vue agrégée et les 5 catégories.

### 12.3 Limites assumées

- classes déséquilibrées (61 % de F, 35 exemples FT) ;
- corpus anglais ancien ; français limité à 481 exigences ;
- une seule étiquette par exigence (alors que certaines sont multi-critères) ;
- traductions produites avec un assistant IA → **à déclarer** dans le rapport académique.

---

## 13. Tests et qualité logicielle

- **216 tests passés, 5 skipped** (tests « live » exigeant Ollama) ;
- `tests/fixtures/sample_model.json` permet le développement parallèle avec un contrat gelé ;
- `test_integration.py` : test de bout en bout `run_pipeline` ;
- `test_ml_model.py`, `test_comparator.py`, `test_ml_data.py` couvrent respectivement le modèle, la comparaison pondérée et le prétraitement ;
- le classifieur **ne lève jamais d'erreur** en production : sans modèle, il renvoie une liste vide et l'analyse continue ;
- organisation en branches `m1/`, `m2/`, `m3/` + fichiers partagés par PR avec relecture.

---

## 14. Choix technologiques

| Besoin | Choix | Justification |
|---|---|---|
| UI | Streamlit | rapidité de prototypage, rendu Mermaid natif |
| Contrat | Pydantic v2 | validation stricte des sorties LLM |
| LLM | Qwen3-VL 4B via Ollama | local → confidentialité, zéro coût, pas de clé API |
| ML | scikit-learn (SVM + logreg, TF-IDF) | interprétable, rapide, suffisant pour du texte court |
| Persistance modèles | joblib | standard sklearn |
| Diagrammes | Mermaid via streamlit-mermaid | texte versionnable, rendu web |
| Tests | pytest | standard Python |
| Package management | requirements.txt | simplicité pédagogique |

---

## 15. Organisation du travail

| Membre | Périmètre | Fichiers clés |
|---|---|---|
| **Membre 1** | Analyse LLM + intégration ML | `src/services/`, `src/ml/classifier.py` |
| **Membre 2** | Contrat, moteur d'architecture, catalogue, données ML | `src/core/`, `src/engine/architecture/`, `src/catalog/`, `data/`, taxonomie |
| **Membre 3** | Évaluation, visualisation, entraînement ML, app | `src/engine/evaluation/`, `src/generators/`, `app.py`, `src/ml/train.py`, `models/`, `reports/` |
| **Partagé** | pipeline, tests d'intégration, README | PR + relecture |

Protocole : branches `m1/...`, `m2/...`, `m3/...` ; merge quotidien sur la branche d'intégration `feature/membre3-evaluation-viz` ; `schemas.py` gelé par consensus ; chaque membre doit pouvoir **expliquer oralement** ses fichiers.

---

## 16. Limites et perspectives

**Limites**

- le diagramme de séquence est un scénario **fixe** de connexion (non généré depuis les besoins) ;
- le comparateur utilise une grille de notes **expert** (1–5) plutôt qu'un modèle appris ;
- classification ML mono-label ;
- LLM 4B local : qualité d'extraction inférieure aux gros modèles cloud (compromis assumé pour la confidentialité).

**Perspectives**

- classification multi-label et calibrage des probabilités ;
- apprentissage des poids de comparaison par retour utilisateur (bandit / AHP) ;
- génération de diagrammes de séquence **par scénario fonctionnel** ;
- fine-tuning d'un petit LLM sur les exigences annotées ;
- évaluation utilisateur (étude avec architectes juniors).

---

## 17. Conclusion

ArchMind AI démontre qu'un **pipeline hybride LLM + ML + règles explicables** peut produire une architecture logicielle non seulement proposée, mais **justifiée et vérifiable** — chaque décision remontant à une exigence, un poids ou une règle. Le classifieur ML, initialement simple outil de recherche, devient un véritable contre-poids statistique face aux hallucinations du LLM, et influence même la décision architecturale via les poids adaptatifs du comparateur.

Le projet illustre une architecture logicielle propre en pratique : contrat unique, séparation des responsabilités par membre, dégradation gracieuse, 216 tests — et livre un outil pédagogique et professionnellement utilisable.

---

## 18. Annexes

- **A** — Fichiers sources : `src/core/schemas.py`, `architecture_rules.py`, `solution_comparator.py`, `validator.py`, `classifier.py`, `pipeline.py`
- **B** — Métriques ML : `reports/ml/rapport_entrainement.md`, `models/metrics.json`, matrices de confusion
- **C** — Documentation : `docs/ml_dataset.md`, `docs/contracts.md`, `docs/architecture.md`, `docs/decisions.md`, `docs/llm_setup.md`
- **D** — Reproduction : `pytest` (216 passed, 5 skipped), `python -m src.ml.classifier "…"`, `streamlit run app.py`
- **E** — Licence des données : PROMISE CC-BY-SA 3.0, Promise+ et DCAI24 CC-BY 4.0
