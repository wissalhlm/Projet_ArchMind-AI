from src.core.schemas import (
    SolutionComparison, 
    OptionEvaluation, 
    CriterionScore,
    ArchitectureModel
)

def compare_architectures(model: ArchitectureModel) -> SolutionComparison:
    """
    Compare les styles architecturaux et génère un objet SolutionComparison.
    Pour l'instant, on simule les scores en fonction du style choisi par le M2.
    """
    
    # 1. Récupérer le style proposé par le M2 (ou un par défaut)
    proposed_style = model.style.name.value if model.style else "Modular Monolith"
    
    # 2. Créer de faux scores (à adapter plus tard selon les besoins réels)
    # On simule une comparaison entre le style proposé et une alternative
    scores_proposed = [
        CriterionScore(criterion="Scalabilité", score=3, comment="Adapté à une équipe de 3."),
        CriterionScore(criterion="Complexité", score=2, comment="Plus simple à maintenir."),
        CriterionScore(criterion="Coût", score=2, comment="Infrastructure réduite.")
    ]
    
    scores_microservices = [
        CriterionScore(criterion="Scalabilité", score=5, comment="Très scalable."),
        CriterionScore(criterion="Complexité", score=5, comment="Très complexe à mettre en place."),
        CriterionScore(criterion="Coût", score=4, comment="Nécessite plus de serveurs.")
    ]
    
    # 3. Calculer les totaux
    total_proposed = sum(s.score for s in scores_proposed)
    total_micro = sum(s.score for s in scores_microservices)
    
    # 4. Créer les options
    option1 = OptionEvaluation(
        option=proposed_style,
        scores=scores_proposed,
        total=total_proposed
    )
    
    option2 = OptionEvaluation(
        option="Microservices",
        scores=scores_microservices,
        total=total_micro
    )
    
    # 5. Créer l'objet final SolutionComparison
    comparison = SolutionComparison(
        subject="Style architectural",
        options=[option1, option2],
        recommended=proposed_style,
        rationale="Le style proposé est plus adapté au budget et à la taille de l'équipe."
    )
    
    return comparison