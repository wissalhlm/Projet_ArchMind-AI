"""Extraction des scénarios de séquence demandés dans la description. Membre 3.

Quand l'utilisateur décrit explicitement des scénarios (« Scénario 1 : passer
une commande… »), le LLM les structure en SequenceScenario : titre + étapes
ordonnées (acteur/composant -> acteur/composant, message, réponse éventuelle,
fragment alt/opt/else/end pour les cas alternatifs et erreurs).

Le résultat n'est JAMAIS bloquant : toute erreur (LLM absent, sortie invalide)
renvoie une liste vide et le générateur retombe sur les scénarios génériques.
"""
from __future__ import annotations

import logging
import unicodedata

from pydantic import BaseModel, Field

from src.core.schemas import SequenceScenario, SequenceStep
from src.services.llm_service import generate_structured

log = logging.getLogger(__name__)

MAX_SCENARIOS = 5
MAX_STEPS = 25
VALID_FRAGMENTS = {"", "alt", "opt", "else", "end"}


# Schéma interne tolérant : tous les champs optionnels pour qu'une sortie
# partielle du petit modèle reste exploitable.
class _Step(BaseModel):
    sender: str = ""
    receiver: str = ""
    message: str = ""
    response: str = ""
    fragment: str = ""
    condition: str = ""


class _Scenario(BaseModel):
    title: str = ""
    steps: list[_Step] = Field(default_factory=list)


class _Scenarios(BaseModel):
    scenarios: list[_Scenario] = Field(default_factory=list)


PROMPT = """La description ci-dessous demande peut-être des diagrammes de séquence
concernant des scénarios précis (ex. « Scénario 1 : passer une commande »).

Si elle n'en demande PAS, renvoie {"scenarios": []}.
Sinon, extrais chaque scénario dans "scenarios" :
- title : nom court du scénario.
- steps : les étapes ORDONNÉES. Chaque étape :
  - sender / receiver : nom de l'acteur ou du composant concerné, tel qu'il
    est désigné dans la description (ex. client, administrateur, livreur,
    frontend, backend, base de données, service de paiement). « le système »,
    « la plateforme » ou « le site » désignent le backend : écris « backend ».
    N'invente pas de participant qui n'est pas cité.
  - message : l'action ou la donnée envoyée, courte.
  - response : la réponse du système si la description en mentionne une, sinon "".
  - fragment : "" pour une étape normale (LA GRANDE MAJORITÉ des étapes),
    "alt" ou "opt" UNIQUEMENT pour un cas alternatif ou une erreur
    explicitement décrite (ex. « si le paiement échoue », « produit
    indisponible »), avec condition = la condition courte. "else" pour
    l'autre branche, "end" pour fermer un fragment.
  - condition : libellé de la condition pour alt/opt, sinon "".

RÈGLES :
1. UNIQUEMENT ce qui est écrit dans la description : n'invente ni scénario,
   ni participant, ni message.
2. Respecte l'ordre des étapes tel que décrit.
3. Pour les erreurs et cas alternatifs explicitement demandés, utilise les
   fragments alt/opt/else/end.
4. Réponds en français, uniquement avec le JSON demandé.

<description>
__DESCRIPTION__
</description>"""


_META_PREFIXES = (
    "prevoit", "prevoy", "represente", "represent", "utilise", "genere",
    "generez", "illustre", "decrit", "assure", "assurez", "montre", "affiche",
)


def _fold(text: str) -> str:
    """Minuscules sans accents (pour comparer les consignes méta)."""
    text = unicodedata.normalize("NFKD", (text or "").lower())
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def _clean_scenario(raw: _Scenario, index: int) -> SequenceScenario | None:
    steps = []
    for s in raw.steps[:MAX_STEPS]:
        sender, receiver, message = s.sender.strip(), s.receiver.strip(), s.message.strip()
        if not sender or not receiver or not message:
            continue
        # Les consignes adressées à l'outil (« prévois les cas… ») ne sont pas
        # des messages du scénario.
        if _fold(message).startswith(_META_PREFIXES):
            continue
        fragment = s.fragment.strip().lower()
        if fragment not in VALID_FRAGMENTS:
            fragment = ""
        steps.append(SequenceStep(
            sender=sender, receiver=receiver, message=message,
            response=s.response.strip(), fragment=fragment,
            condition=s.condition.strip(),
        ))
    if len(steps) < 2:
        return None

    # Garde-fou : un alt/opt sans condition distincte du message est ignoré.
    for s in steps:
        if s.fragment in ("alt", "opt"):
            cond = s.condition.strip().lower()
            if not cond or cond == s.message.strip().lower():
                s.fragment, s.condition = "", ""

    # Si malgré tout la majorité des étapes ouvrent un fragment (le petit
    # modèle abuse d'alt), on les ignore tous : une suite d'alt imbriqués
    # n'a pas de sens en UML.
    opens = sum(1 for s in steps if s.fragment in ("alt", "opt"))
    if opens > max(1, len(steps) // 2):
        for s in steps:
            s.fragment, s.condition = "", ""

    # Équilibre des fragments : else/end sans alt/opt ouvert sont ignorés
    # (sinon les messages disparaîtraient du diagramme).
    depth = 0
    for s in steps:
        if s.fragment in ("alt", "opt"):
            depth += 1
        elif s.fragment == "end":
            if depth > 0:
                depth -= 1
            else:
                s.fragment = ""
        elif s.fragment == "else" and depth == 0:
            s.fragment = ""

    title = " ".join(raw.title.split())[:120] or f"Scénario {index}"
    return SequenceScenario(title=title, steps=steps)


def extract_sequence_scenarios(description: str) -> list[SequenceScenario]:
    """Scénarios demandés dans la description ([] si aucun ou en cas d'erreur)."""
    if not description or not description.strip():
        return []
    prompt = PROMPT.replace("__DESCRIPTION__", description.strip())

    def parse(data: dict) -> list[SequenceScenario]:
        scenarios = _Scenarios.model_validate(data).scenarios
        cleaned = [_clean_scenario(s, i + 1) for i, s in enumerate(scenarios)]
        return [s for s in cleaned if s is not None][:MAX_SCENARIOS]

    try:
        return generate_structured(prompt, _Scenarios.model_json_schema(), parse)
    except Exception as exc:  # LLM absent ou sortie irrécupérable : non bloquant
        log.warning("Extraction des scénarios indisponible : %s", exc)
        return []
