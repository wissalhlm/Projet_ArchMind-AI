# Contrat de données

Source de vérité : `src/core/schemas.py` (`ArchitectureModel`).

Flux :
1. Membre 1 produit `ProjectRequirements`.
2. Membre 2 produit `ArchitectureModel` (style, composants, relations, décisions).
3. Membre 3 ajoute `comparisons`, `validation`, puis les diagrammes et le rapport.

Règles :
- Les `id` des besoins (`FR-xx`, `NFR-xx`, `C-xx`) sont référencés par `satisfies` et `related_requirements`.
- `ComponentRelationship.source/target` référencent des `ArchitectureComponent.id`.
- Les diagrammes sont du code Mermaid (str).
- Exemple complet : `tests/fixtures/sample_model.json`.
