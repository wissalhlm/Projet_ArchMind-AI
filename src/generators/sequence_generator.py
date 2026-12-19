"""Générateurs des diagrammes de séquence (Mermaid). Propriétaire : Membre 3.

Chaque diagramme est construit à partir des données RÉELLES du modèle :
les participants sont les composants et les messages sont les relations
(source -> cible, type, protocole). Aucun participant ni message n'est
inventé. `count` scénarios distincts sont produits : d'abord les chaînes
d'interactions les plus longues du graphe de relations, puis des scénarios
centrés sur chaque besoin (fonctionnel puis non fonctionnel) couvert par
les composants.
"""
from __future__ import annotations

import logging
import re
import unicodedata
from dataclasses import dataclass

from src.core.enums import ComponentType as T, RelationType as R
from src.core.schemas import (
    ArchitectureComponent,
    ArchitectureModel,
    ComponentRelationship,
    SequenceScenario,
)
from src.generators.component_generator import escape_label, safe_id

log = logging.getLogger(__name__)

REL_LABELS = {
    R.CALLS: "appelle", R.READS: "lit", R.WRITES: "écrit",
    R.PUBLISHES: "publie", R.SUBSCRIBES: "s'abonne", R.DEPENDS_ON: "dépend de",
}
MAX_DEPTH = 3
MAX_PATHS = 200
MAX_LABEL = 120

# Acteurs humains fréquents : jamais des composants du modèle.
_ACTOR_WORDS = {
    "client", "cliente", "customer", "utilisateur", "user", "admin",
    "administrateur", "administratrice", "gestionnaire", "manager", "livreur",
    "livreuse", "driver", "coursier", "invite", "invité", "guest", "operateur",
    "opérateur", "agent", "support", "technicien", "technicienne", "fournisseur",
    "etudiant", "étudiant", "eleve", "élève", "professeur", "enseignant",
    "patient", "docteur", "médecin", "medecin", "abonne", "abonné", "membre",
    "voyageur", "voyageuse", "passager", "passagere", "passagère", "employe",
    "employé", "vendeur", "vendeuse", "acheteur", "acheteuse", "cliente",
}

# Groupes de synonymes FR/EN : deux noms qui partagent un groupe se ressemblent.
_TOKEN_GROUPS = [
    {"paiement", "payment", "payer", "checkout", "carte", "billing"},
    {"commande", "order", "orders", "basket", "panier"},
    {"livraison", "delivery", "shipping", "livreur", "driver"},
    {"notification", "notifications", "email", "e-mail", "mail", "sms", "alerte"},
    {"catalogue", "catalog", "produit", "product", "products", "article", "stock"},
    {"utilisateur", "user", "users", "client", "customer", "compte", "account"},
    {"auth", "authentification", "authentication", "identite", "identity", "login"},
    {"base", "donnees", "data", "database", "db"},
    {"frontend", "front", "interface", "web", "application", "mobile"},
    {"backend", "serveur", "server", "api", "systeme", "system", "plateforme", "platform"},
    {"video", "media", "fichier", "file"},
    {"passerelle", "gateway"},
    {"seance", "slot", "creneau"},
]

# Filet de sécurité : mot-clé -> type de composant (si le matching par nom échoue).
_TYPE_FALLBACK = [
    (("base de donnees", "database", "données"), T.DATABASE),
    (("frontend", "interface utilisateur", "front-end"), T.FRONTEND),
    (("backend", "serveur", "api", "système", "systeme"), T.BACKEND),
    (("authentification", "auth", "identité"), T.AUTH),
    (("paiement", "payment"), None),   # None = chercher « payment » dans les noms
]


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", (text or "").lower())
    return "".join(ch for ch in text if not unicodedata.combining(ch))


_GROUP_OF = {word: i for i, group in enumerate(_TOKEN_GROUPS) for word in group}


# Verbes d'action : « livreur consulte… » = le livreur est l'émetteur.
_ACTIVE_VERBS = {
    "consulte", "consultent", "met", "prend", "prennent", "attribue",
    "attribuent", "cree", "creent", "passe", "passent", "ajoute", "ajoutent",
    "confirme", "confirment", "effectue", "effectuent", "suit", "suivent",
    "gere", "gerent", "recherche", "recherchent", "reserve", "reservent",
    "annule", "annulent", "valide", "valident", "saisit", "saisissent",
    "lance", "lancent", "soumet", "soumettent", "paie", "paient", "commande",
    "commandent", "demarre", "demarrent", "connecte", "connectent", "inscrit",
    "inscrivent", "publie", "publient", "modifie", "modifient", "supprime",
    "suppriment", "accepte", "acceptent", "refuse", "refusent",
}
_ACTOR_STOPWORDS = {"le", "la", "les", "un", "une", "des", "son", "sa", "ses",
                    "leur", "leurs", "de", "du", "en", "a", "au"}


def _name_signature(text: str) -> set[int]:
    """Ensemble des groupes de synonymes couverts par le texte (pluriels tolérés)."""
    sig = set()
    for token in re.findall(r"[a-z0-9]+", _normalize(text)):
        variants = {token}
        if token.endswith("es") and len(token) > 4:
            variants.add(token[:-2])
        if token.endswith("s") and len(token) > 3:
            variants.add(token[:-1])
        for variant in variants:
            if variant in _GROUP_OF:
                sig.add(_GROUP_OF[variant])
    return sig


def _message_label(rel: ComponentRelationship) -> str:
    text = rel.description or REL_LABELS.get(rel.type, rel.type.value)
    if rel.protocol:
        text = f"{text} ({rel.protocol})"
    return escape_label(text)


def _display_name(name: str) -> str:
    """Nom lisible pour `participant ... as <nom>` (sans caractères de syntaxe)."""
    return re.sub(r"\s+", " ", re.sub(r"[()\[\]{}<>\"']", "", name)).strip() or "Composant"


def _enum_paths(model: ArchitectureModel) -> list[list[ComponentRelationship]]:
    """Chaînes de relations réelles, de la plus longue à la plus courte."""
    by_id = {c.id for c in model.components}
    adj: dict[str, list[ComponentRelationship]] = {}
    for rel in model.relationships:
        if rel.source in by_id and rel.target in by_id and rel.source != rel.target:
            adj.setdefault(rel.source, []).append(rel)

    # On part des points d'entrée (frontend, gateway) puis des autres composants.
    starts = [c.id for c in model.components if c.type in (T.FRONTEND, T.GATEWAY)]
    starts += [c.id for c in model.components if c.id not in starts]

    paths: list[list[ComponentRelationship]] = []
    seen: set[tuple] = set()

    def dfs(node: str, chain: list[ComponentRelationship], visited: set[str]) -> None:
        if chain:
            key = tuple((r.source, r.target, r.type.value) for r in chain)
            if key not in seen:
                seen.add(key)
                paths.append(list(chain))
        if len(chain) >= MAX_DEPTH or len(paths) >= MAX_PATHS:
            return
        for rel in adj.get(node, []):
            if rel.target not in visited:
                dfs(rel.target, chain + [rel], visited | {rel.target})

    for start in starts:
        dfs(start, [], {start})
    paths.sort(key=lambda p: -len(p))
    return paths


def _scenario_for_requirement(model: ArchitectureModel, req_id: str):
    """Scénario centré sur un besoin : participants = composants qui le
    satisfont + voisins directs, messages = relations réelles entre eux."""
    seeds = {c.id for c in model.components if req_id in c.satisfies}
    if not seeds:
        return None
    participants = set(seeds)
    for rel in model.relationships:
        if rel.source in participants or rel.target in participants:
            participants.update((rel.source, rel.target))
    ordered = [c.id for c in model.components if c.id in participants]
    messages = [r for r in model.relationships
                if r.source in participants and r.target in participants]
    if not messages:
        return None
    return ordered, messages


def _signature(participants: list[str], messages: list[ComponentRelationship]) -> tuple:
    return (tuple(participants),
            tuple((r.source, r.target, r.type.value) for r in messages))


def _render(model: ArchitectureModel, participants: list[str],
            messages: list[ComponentRelationship]) -> str:
    by_id = {c.id: c for c in model.components}
    lines = ["sequenceDiagram"]

    first = by_id.get(participants[0])
    if first is not None and first.type == T.FRONTEND:
        lines.append("    actor Utilisateur")
        lines.append(f"    Utilisateur->>{safe_id(first.id)}: Requête utilisateur")

    for pid in participants:
        comp = by_id[pid]
        lines.append(f"    participant {safe_id(pid)} as {_display_name(comp.name)}")

    if messages:
        for rel in messages:
            lines.append(f"    {safe_id(rel.source)}->>{safe_id(rel.target)}: {_message_label(rel)}")
    else:
        lines.append(f"    Note over {safe_id(participants[0])}: Aucune interaction modélisée")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- #
# Scénarios décrits dans la demande (SequenceScenario)
# --------------------------------------------------------------------------- #
@dataclass
class _Resolved:
    kind: str            # "actor" | "component" | "participant"
    comp: ArchitectureComponent | None
    label: str


def _resolve_participant(name: str, model: ArchitectureModel) -> _Resolved:
    """Associe un nom cité dans le scénario à un composant du modèle.

    Ordre : acteur humain -> matching par signature de synonymes ->
    filets par type -> participant générique (nom tel que décrit).
    """
    label = " ".join((name or "").split())[:MAX_LABEL] or "?"
    norm = _normalize(label)
    tokens = set(re.findall(r"[a-z0-9]+", norm))

    if tokens & _ACTOR_WORDS or any(w in norm for w in ("livreur", "administrateur", "client ")):
        return _Resolved("actor", None, label)

    sig = _name_signature(label)
    best, best_score = None, 0
    for comp in model.components:
        comp_sig = _name_signature(f"{comp.id} {comp.name}")
        score = len(sig & comp_sig)
        # Bonus si le nom normalisé est contenu dans le nom du composant.
        if norm and norm in _normalize(comp.name):
            score += 2
        if score > best_score:
            best, best_score = comp, score
    if best is not None and best_score > 0:
        return _Resolved("component", best, best.name)

    for keywords, ctype in _TYPE_FALLBACK:
        if any(k in norm for k in keywords):
            if ctype is None:
                ctype = T.EXTERNAL
            match = next((c for c in model.components if c.type == ctype), None)
            if match is not None:
                return _Resolved("component", match, match.name)

    return _Resolved("participant", None, label)


def _remap_to_domain(res: _Resolved, message: str, model: ArchitectureModel) -> _Resolved:
    """Si l'endpoint est retombé sur le backend fourre-tout, on cherche le
    composant dont le nom correspond au vocabulaire du message
    (« stocks » -> product_catalog, « e-mail » -> notification…)."""
    if res.comp is None or res.comp.type != T.BACKEND:
        return res
    msg_sig = _name_signature(message)
    if not msg_sig:
        return res
    best, best_score = None, 0
    for comp in model.components:
        if comp.id == res.comp.id or comp.type in (T.BACKEND, T.EXTERNAL):
            continue
        score = len(msg_sig & _name_signature(f"{comp.id} {comp.name}"))
        if score > best_score:
            best, best_score = comp, score
    if best is not None and best_score > 0:
        return _Resolved("component", best, best.name)
    return res


def _maybe_swap(src: _Resolved, dst: _Resolved, message: str):
    """Si le message commence par le nom de l'acteur destinataire suivi d'un
    verbe d'action (« livreur consulte ses livraisons »), le vrai émetteur est
    cet acteur : on inverse le sens de la flèche."""
    if dst.kind != "actor" or src.kind == "actor":
        return src, dst
    norm_msg = " " + _normalize(message).strip() + " "
    for token in re.findall(r"[a-z0-9]+", _normalize(dst.label)):
        if len(token) < 4 or token in _ACTOR_STOPWORDS:
            continue
        idx = norm_msg.find(" " + token + " ")
        if idx == 0:
            rest = norm_msg[len(token) + 2:].strip().split()
            if rest and rest[0] in _ACTIVE_VERBS:
                return dst, src
    return src, dst


def _render_scenario(model: ArchitectureModel, scenario: SequenceScenario) -> str:
    """Diagramme de séquence fidèle au scénario décrit par l'utilisateur."""
    lines = ["sequenceDiagram"]
    cache: dict[str, _Resolved] = {}
    participants: dict[str, _Resolved] = {}   # ref -> résolution finale (après remap)
    order: list[str] = []

    def ref_of(r: _Resolved) -> str:
        return safe_id(r.comp.id) if r.comp else safe_id("p_" + _normalize(r.label))

    def endpoint(name: str, message: str) -> _Resolved:
        key = _normalize(name)
        if key not in cache:
            cache[key] = _resolve_participant(name, model)
        return _remap_to_domain(cache[key], message, model)

    def register(r: _Resolved) -> None:
        ref = ref_of(r)
        if ref not in participants:
            participants[ref] = r
            order.append(ref)

    depth = 0
    for step in scenario.steps:
        raw_src = endpoint(step.sender, "")
        raw_dst = endpoint(step.receiver, "")
        src = _remap_to_domain(raw_src, step.message, model)
        dst = _remap_to_domain(raw_dst, step.message, model)
        same_raw = ((raw_src.comp is not None and raw_src.comp is raw_dst.comp)
                    or (raw_src.comp is None and raw_dst.comp is None
                        and _normalize(raw_src.label) == _normalize(raw_dst.label)))
        if src.comp is not None and src.comp is dst.comp:
            if same_raw and src.comp is not raw_src.comp:
                dst, src = src, raw_src      # « le système vérifie les stocks »
                                                # -> backend -> product_catalog
            elif same_raw:
                continue                     # auto-message sans intérêt
            else:
                src = raw_src                # le remap fusionnerait les deux bouts
        src, dst = _maybe_swap(src, dst, step.message)
        register(src)
        register(dst)

        fragment = step.fragment.strip().lower()
        if fragment == "end":
            if depth > 0:
                lines.append("    end")
                depth -= 1
            continue
        if fragment in ("alt", "opt"):
            cond = escape_label(step.condition) if step.condition else ("si" if fragment == "alt" else "optionnel")
            lines.append(f"    {fragment} {cond}")
            depth += 1
        elif fragment == "else":
            if depth > 0:
                lines.append("    else")

        src_ref, dst_ref = ref_of(src), ref_of(dst)
        lines.append(f"    {src_ref}->>{dst_ref}: {escape_label(step.message)}")
        if step.response:
            lines.append(f"    {dst_ref}-->>{src_ref}: {escape_label(step.response)}")

    while depth > 0:  # fragments laissés ouverts par le LLM
        lines.append("    end")
        depth -= 1

    # Déclarations en tête, dans l'ordre d'apparition.
    decls = []
    for ref in order:
        r = participants[ref]
        if r.kind == "actor":
            name = _display_name(r.label)
            decls.append(f"    actor {ref} as {name[:1].upper()}{name[1:]}")
        elif r.comp is not None:
            decls.append(f"    participant {ref} as {_display_name(r.label)}")
        else:
            name = _display_name(r.label)
            decls.append(f"    participant {ref} as {name[:1].upper()}{name[1:]}")
    return lines[0] + "\n" + "\n".join(decls) + "\n" + "\n".join(lines[1:]) + "\n"


def generate_sequence_diagrams(model: ArchitectureModel, count: int = 1) -> list[str]:
    """`count` diagrammes de séquence Mermaid, construits sur les données du modèle."""
    count = max(1, min(int(count or 1), 10))
    if not model.components:
        return []

    # 1. Scénarios explicitement demandés dans la description.
    scenarios = model.requirements.sequence_scenarios
    if scenarios:
        rendered = []
        for i in range(count):
            scenario = scenarios[i % len(scenarios)]
            try:
                rendered.append(_render_scenario(model, scenario))
            except Exception as exc:
                log.warning("Scénario « %s » non rendu : %s", scenario.title, exc)
        if rendered:
            return rendered

    scenarios: list[tuple[list[str], list[ComponentRelationship]]] = []
    seen: set[tuple] = set()

    def add(participants: list[str], messages: list[ComponentRelationship]) -> None:
        sig = _signature(participants, messages)
        if sig not in seen:
            seen.add(sig)
            scenarios.append((participants, messages))

    # 1. Chemins d'interactions réelles (frontend -> backend -> db, etc.)
    for chain in _enum_paths(model):
        participants = [chain[0].source] + [r.target for r in chain]
        add(participants, chain)

    # 2. Scénarios centrés sur les besoins couverts (FR puis NFR)
    req_ids = ([r.id for r in model.requirements.functional]
               + [r.id for r in model.requirements.non_functional])
    for req_id in req_ids:
        scenario = _scenario_for_requirement(model, req_id)
        if scenario:
            add(*scenario)

    # 3. Filet de sécurité : au moins un composant -> diagramme minimal.
    if not scenarios:
        add([model.components[0].id], [])

    # `count` demandés : on boucle sur les scénarios réels si nécessaire.
    return [_render(model, *scenarios[i % len(scenarios)]) for i in range(count)]
