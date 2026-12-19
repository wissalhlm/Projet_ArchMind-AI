"""Rapport Markdown complet à partir de l'ArchitectureModel. Propriétaire : Membre 3."""
from src.core.schemas import ArchitectureModel


def _title(value: str) -> str:
    return value.replace("_", " ").title()


ML_MIN_CONFIDENCE = 0.60  # en dessous, la prédiction ML n'est ni un accord ni une alerte


def generate_markdown_report(model: ArchitectureModel, effort=None) -> str:
    """Génère un rapport complet en Markdown à partir de l'ArchitectureModel.

    `effort` : estimation d'effort facultative (src.ml.effort_estimator.EffortEstimate).
    """
    req = model.requirements
    report = f"# Rapport d'Architecture : {req.project_name}\n\n"
    report += f"**Résumé :** {req.summary}\n\n"

    # 1. Besoins
    report += "## 1. Besoins extraits\n"
    for r in req.functional:
        report += f"- **{r.id}** {r.description} *(priorité : {r.priority.value})*\n"
    for r in req.non_functional:
        report += f"- **{r.id}** [{r.category.value}] {r.description} *(priorité : {r.priority.value})*\n"
    for c in req.constraints:
        report += f"- **{c.id}** contrainte {c.type.value} : {c.description}\n"
    if req.missing_info:
        report += "\n**Informations manquantes :** " + " ; ".join(req.missing_info) + "\n"
    report += "\n"

    # 2. Classification ML
    if req.ml_classification:
        confident = [c for c in req.ml_classification if c.confidence >= ML_MIN_CONFIDENCE]
        agree = sum(c.agrees_with_llm for c in confident)
        uncertain = len(req.ml_classification) - len(confident)
        report += "## 2. Second avis du modèle de Machine Learning\n"
        report += (f"Le classifieur (TF-IDF + SVM, entraîné sur des exigences annotées) confirme "
                   f"{agree} besoin(s) sur {len(req.ml_classification)}"
                   + (f" ; {uncertain} prédiction(s) trop incertaine(s) pour conclure" if uncertain else "")
                   + ".\n\n")
        report += "| Besoin | Classe ML | Confiance | Statut |\n|---|---|---|---|\n"
        for c in req.ml_classification:
            status = ("Alerte : " + c.alert if c.alert
                      else "ML incertain" if c.confidence < ML_MIN_CONFIDENCE or not c.agrees_with_llm
                      else "Accord")
            report += f"| {c.requirement_id} | {c.ml_label_name} | {c.confidence:.0%} | {status} |\n"
        report += "\n"

    # 3. Style architectural
    if model.style:
        report += "## 3. Style Architectural Recommandé\n"
        report += f"**Choix :** {_title(model.style.name.value)}\n\n"
        report += f"**Justification :** {model.style.justification}\n\n"
        if model.style.alternatives_considered:
            report += "**Alternatives étudiées :** " + ", ".join(_title(a.value) for a in model.style.alternatives_considered) + "\n\n"

    # 4. Composants
    report += "## 4. Composants du Système\n"
    report += "| Nom du Composant | Type | Technologies | Responsabilité | Besoins couverts |\n"
    report += "|---|---|---|---|---|\n"
    for comp in model.components:
        report += (f"| {comp.name} | {_title(comp.type.value)} | {', '.join(comp.technologies) or '-'} | "
                   f"{comp.responsibility} | {', '.join(comp.satisfies) or '-'} |\n")
    report += "\n"

    # 5. Relations
    if model.relationships:
        report += "## 5. Interactions entre Composants\n"
        for rel in model.relationships:
            protocol = f", {rel.protocol}" if rel.protocol else ""
            report += f"- **{rel.source}** -> **{rel.target}** ({rel.type.value.upper()}{protocol})\n"
        report += "\n"

    # 6. Comparaison
    if model.comparisons:
        report += "## 6. Comparaison des solutions\n"
        for comp in model.comparisons:
            report += f"### Sujet : {comp.subject}\n"
            criteria = [s.criterion for s in comp.options[0].scores]
            report += "| Option | " + " | ".join(criteria) + " | Total pondéré |\n"
            report += "|---|" + "---|" * (len(criteria) + 1) + "\n"
            for option in comp.options:
                report += (f"| {_title(option.option)} | " + " | ".join(f"{s.score}/5" for s in option.scores)
                           + f" | **{option.total}** |\n")
            report += f"\n**Recommandation :** {_title(comp.recommended)}\n\n*Raison :* {comp.rationale}\n\n"

    # 7. Décisions
    if model.decisions:
        report += "## 7. Décisions architecturales\n"
        for d in model.decisions:
            report += f"- **{d.id} {d.title}** : {d.choice}. {d.justification}"
            if d.alternatives:
                report += f" *(alternatives : {', '.join(d.alternatives)})*"
            report += "\n"
        report += "\n"

    # 8. Validation
    if model.validation:
        report += "## 8. Validation de cohérence\n"
        report += f"**Modèle valide :** {'oui' if model.validation.is_valid else 'non'}\n\n"
        for issue in model.validation.issues:
            report += f"- [{issue.severity.value.upper()}] {issue.message}\n"
        if not model.validation.issues:
            report += "Aucun problème détecté.\n"
        report += "\n"

    # 9. Estimation d'effort
    if effort is not None:
        report += "## 9. Estimation d'effort\n"
        report += (f"**Effort estimé :** entre {effort.effort_hours_min:.0f} et {effort.effort_hours_max:.0f} "
                   f"heures-personnes (valeur centrale : {effort.effort_hours_point:.0f} h).\n\n")
        report += (f"Soit environ {effort.person_days_point:.0f} jours-personnes, ou {effort.weeks_point:.1f} "
                   f"semaine(s) pour une équipe de {effort.team_size} personne(s).\n\n")
        fp = effort.function_points
        report += (f"Détail du calcul (modèle ML `{effort.model_name}`, entraîné sur des projets réels PROMISE) : "
                   f"points de fonction estimés EI={fp['EI']}, EO={fp['EO']}, EQ={fp['EQ']}, ILF={fp['ILF']}, "
                   f"EIF={fp['EIF']} ; total non ajusté {effort.ufp}.\n\n")
        for warning in effort.warnings:
            report += f"- {warning}\n"
        report += ("\n*Ordre de grandeur indicatif, à affiner avec l'équipe : l'estimation d'effort reste "
                   "imprécise, même pour des experts.*\n\n")

    # 10. Diagrammes
    report += "## 10. Diagrammes Techniques\n"
    for title, code in (("C4 Container", model.diagrams.c4_container), ("UML Component", model.diagrams.component)):
        if code:
            report += f"### {title}\n```mermaid\n{code.strip()}\n```\n\n"
    titled = model.requirements.sequence_scenarios
    for i, code in enumerate(model.diagrams.sequences, 1):
        label = titled[(i - 1) % len(titled)].title if titled else f"Scénario {i}"
        report += f"### UML Sequence — {label}\n```mermaid\n{code.strip()}\n```\n\n"
    if not any((model.diagrams.c4_container, model.diagrams.component, model.diagrams.sequences)):
        report += "*(Les diagrammes Mermaid sont générés dans l'interface de l'application).*\n\n"
    return report
