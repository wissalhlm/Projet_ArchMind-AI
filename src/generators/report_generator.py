from src.core.schemas import ArchitectureModel

def generate_markdown_report(model: ArchitectureModel) -> str:
    """Génère un rapport complet en Markdown à partir de l'ArchitectureModel."""
    
    # En-tête
    report = f"# Rapport d'Architecture : {model.requirements.project_name}\n\n"
    report += f"**Résumé :** {model.requirements.summary}\n\n"
    
    # 1. Style Architectural
    if model.style:
        report += "## 1. Style Architectural Recommandé\n"
        report += f"**Choix :** {model.style.name.value.replace('_', ' ').title()}\n\n"
        report += f"**Justification :** {model.style.justification}\n\n"
    
    # 2. Composants
    report += "## 2. Composants du Système\n"
    report += "| Nom du Composant | Type | Responsabilité |\n"
    report += "|---|---|---|\n"
    for comp in model.components:
        comp_type = comp.type.value.replace('_', ' ').title()
        report += f"| {comp.name} | {comp_type} | {comp.responsibility} |\n"
    report += "\n"
    
    # 3. Relations
    if model.relationships:
        report += "## 3. Interactions entre Composants\n"
        for rel in model.relationships:
            rel_type = rel.type.value.replace('_', ' ').upper()
            report += f"- **{rel.source}** -> **{rel.target}** ({rel_type})\n"
        report += "\n"
        
    # 4. Comparaison des solutions
    if model.comparisons:
        report += "## 4. Comparaison et Décisions\n"
        for comp in model.comparisons:
            report += f"### Sujet : {comp.subject}\n"
            report += f"**Recommandation :** {comp.recommended.replace('_', ' ').title()}\n\n"
            report += f"*Raison :* {comp.rationale}\n\n"
            
    # 5. Diagrammes (indication)
    report += "## 5. Diagrammes Techniques\n"
    report += "*(Les diagrammes Mermaid sont générés dans l'interface de l'application).*\n\n"
    
    return report