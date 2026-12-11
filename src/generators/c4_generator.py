"""Générateur du diagramme C4 Container (Mermaid). Propriétaire : Membre 3.

Représente UNIQUEMENT les données réelles de l'ArchitectureModel :
- « système externe » : composants de type EXTERNAL, hors de la frontière ;
- « système logiciel » : sous-graphe frontière nommé d'après le projet ;
- « conteneur » : frontend, backend, auth, gateway, service, database,
  storage, cache, message_broker ;
- « composant » : modules métier (type MODULE), regroupés dans le conteneur
  backend quand il existe ;
- relations : uniquement celles du modèle (type + protocole), jamais de
  flèche inventée.
"""
from __future__ import annotations

from src.core.enums import ComponentType as T, RelationType as R
from src.core.schemas import ArchitectureComponent, ArchitectureModel
from src.generators.component_generator import escape_label, safe_id

STEREOTYPE = {
    T.EXTERNAL: "système externe",
    T.MODULE: "composant",
}
CYLINDER_TYPES = {T.DATABASE, T.STORAGE}
REL_LABELS = {
    R.CALLS: "appelle", R.READS: "lit", R.WRITES: "écrit",
    R.PUBLISHES: "publie", R.SUBSCRIBES: "s'abonne", R.DEPENDS_ON: "dépend de",
}
ASYNC = (R.PUBLISHES, R.SUBSCRIBES)


def _kind(comp: ArchitectureComponent) -> str:
    """Niveau C4 de l'élément."""
    if comp.type == T.EXTERNAL:
        return "external"
    if comp.type == T.MODULE:
        return "component"
    return "container"


def _techs(comp: ArchitectureComponent) -> str:
    return f"<br/><i>[{escape_label(', '.join(comp.technologies))}]</i>" if comp.technologies else ""


def _label(comp: ArchitectureComponent) -> str:
    return f"«{STEREOTYPE.get(comp.type, 'conteneur')}» {escape_label(comp.name)}{_techs(comp)}"


def _node(comp: ArchitectureComponent) -> str:
    """Nœud Mermaid dont la forme dépend du niveau C4."""
    nid, label = safe_id(comp.id), _label(comp)
    if comp.type == T.EXTERNAL:
        return f'    {nid}{{{{"{label}"}}}}'
    if comp.type == T.MODULE:
        return f'    {nid}(["{label}"])'
    if comp.type in CYLINDER_TYPES:
        return f'    {nid}[("{label}")]'
    return f'    {nid}["{label}"]'


def generate_c4_diagram(model: ArchitectureModel) -> str:
    """Code Mermaid du diagramme C4 Container (appelé par src/pipeline.py)."""
    if not model.components:
        return 'flowchart TD\n    A["Aucun composant"]'

    project = escape_label(model.requirements.project_name)
    lines = [
        "---",
        f"title: C4 Container — {project}",
        "---",
        "flowchart TD",
        f'    subgraph sys_box["«système logiciel» {project}"]',
        "        direction TB",
    ]

    containers = [c for c in model.components if _kind(c) == "container"]
    modules = [c for c in model.components if _kind(c) == "component"]
    externals = [c for c in model.components if _kind(c) == "external"]

    # Les modules métier sont des composants C4 à l'intérieur du conteneur backend.
    backend = next((c for c in containers if c.type == T.BACKEND), None)
    nested = {m.id for m in modules} if backend else set()

    for comp in containers:
        if backend is not None and comp.id == backend.id and nested:
            inner = "\n".join("            " + _node(m).lstrip() for m in modules)
            lines += [
                f'        subgraph {safe_id(comp.id)}_box["{_label(comp)}"]',
                "            direction TB",
                f'            {safe_id(comp.id)}["«conteneur» {escape_label(comp.name)}{_techs(comp)}"]',
                inner,
                "        end",
            ]
        else:
            lines.append("        " + _node(comp).lstrip())
    for comp in modules:
        if comp.id not in nested:
            lines.append("        " + _node(comp).lstrip())
    lines.append("    end")

    for comp in externals:
        lines.append(_node(comp))

    # Relations réelles uniquement : source et cible connues, pas de boucle.
    known = {c.id for c in model.components}
    seen_edges: set[tuple] = set()
    for rel in model.relationships:
        if rel.source == rel.target or rel.source not in known or rel.target not in known:
            continue
        key = (rel.source, rel.target, rel.type.value)
        if key in seen_edges:
            continue
        seen_edges.add(key)
        label = REL_LABELS.get(rel.type, rel.type.value)
        detail = rel.description or ""
        if rel.protocol:
            detail = f"{detail} ({rel.protocol})" if detail else rel.protocol
        text = f"{label} — {detail}" if detail else label
        arrow = "-.->" if rel.type in ASYNC else "-->"
        lines.append(f'    {safe_id(rel.source)} {arrow}|"{escape_label(text)}"| {safe_id(rel.target)}')

    lines += [
        "    classDef container fill:#E3F2FD,stroke:#1565C0,color:#0D47A1",
        "    classDef component fill:#E8F5E9,stroke:#2E7D32,color:#1B5E20",
        "    classDef external fill:#ECEFF1,stroke:#455A64,color:#263238,stroke-dasharray:4 3",
    ]
    for comp in model.components:
        kind = _kind(comp)
        lines.append(f"    class {safe_id(comp.id)} {kind}")
    return "\n".join(lines) + "\n"
