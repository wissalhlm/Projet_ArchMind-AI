"""Estimateur d'effort en heures-personnes.

Pipeline :
    ProjectRequirements + ArchitectureModel
        -> comptage approximatif des points de fonction (règles déterministes)
        -> modèle ML entraîné sur PROMISE China (src/ml/train_effort.py)
        -> fourchette d'effort + confiance

Le LLM n'est pas utilisé ici : les chiffres viennent du modèle ML, pas d'une génération libre.
"""
from __future__ import annotations

import logging
import re
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Optional

import joblib
import numpy as np
import pandas as pd

from src.core.enums import ComponentType, ConstraintType
from src.core.schemas import ArchitectureModel, ProjectRequirements
from src.engine.architecture.architecture_rules import extract_context
from src.ml.paths import EFFORT_MODEL_PATH, EFFORT_SIZE_MODEL_PATH

log = logging.getLogger(__name__)

CHINA_MIN_UFP = 50  # plus petit projet du dataset China (en points de fonction non ajustés)

# --------------------------------------------------------------------------- #
# Comptage approximatif des points de fonction
# --------------------------------------------------------------------------- #
EI_KEYWORDS = {
    "creer", "creation", "creer", "ajouter", "ajout", "enregistrer", "importer",
    "televerser", "uploader", "soumettre", "payer", "paiement", "modifier",
    "mettre a jour", "supprimer", "edition", "editer", "gerer", "valider",
    "repondre", "corriger", "noter", "planifier", "reserver", "reservation",
    "inscrire", "inscription", "publier", "publication", "deposer", "depot",
    "passage", "passer", "repondre aux questions", "soumettre reponses",
    "accepter", "refuser", "approuver", "rejeter", "annuler", "rembourser",
    "administrer", "importer planning", "publier disponibilites",
    # Formes conjuguées fréquentes dans les phrases de besoins
    "creent", "cree", "crees", "ajoutent", "ajoute", "enregistrent",
    "enregistre", "saisissent", "saisit", "saisie", "saisir", "gerent",
    "gere", "gerez", "prescrivent", "prescrit", "prescrire", "prennent",
    "prend", "planifient", "planifie", "publient", "publie", "importent",
    "importe", "reservent", "reserve", "acquierent", "accepte", "acceptent",
    "refuse", "refusent", "paient", "paye", "payent", "modifient",
    "modifie", "suppriment", "supprime", "valident", "valide", "inscrivent",
    "inscrit", "deposent", "depose", "soumettent", "soumet", "corrigent",
    "corrige", "attribuent", "attribue", "assigne", "assignent",
    "programment", "programme", "diagnostiquer",
}
EO_KEYWORDS = {
    "exporter", "export", "telecharger", "telechargement", "imprimer", "print",
    "envoyer", "notification", "email", "mail", "rapport", "report", "partager",
    "share", "certificat", "recu", "recu", "facture", "invoice", "sms",
    "afficher rapport", "generer rapport", "envoyer email", "notification",
    "resultat", "score", "bilan", "releve", "attestation", "document genere",
    "generer", "editer", "repondre", "envoyer sms", "recevoir email",
    "envoient", "envoie", "generent", "genere", "exportent", "exporte",
    "telechargent", "telecharge", "impriment", "imprime", "partagent",
    "partage", "recoivent", "recoit", "informent", "notifiient",
}
EQ_KEYWORDS = {
    "consulter", "consultation", "rechercher", "recherche", "filtrer", "afficher",
    "visualiser", "voir", "lister", "liste", "detail", "details", "obtenir",
    "get", "search", "view", "list", "show", "display", "consult", "suivre",
    "suivi", "statistiques", "statistique", "dashboard", "tableau de bord",
    "passer", "passage", "examiner", "analyser", "analyse", "evaluer",
    "consulter disponibilites", "consulter historique", "voir disponibilites",
    "rechercher professeurs", "afficher profil", "lister reservations",
    "consultent", "consulte", "recherchent", "recherche", "filtrent",
    "filtre", "affichent", "affiche", "visualisent", "visualise", "listent",
    "suivent", "suit", "voient", "voit", "obtiennent", "obtient",
    "verifient", "verifie", "comparent", "compare", "evalurent", "evalue",
    "prennent", "prend",
}
ENTITY_KEYWORDS = {
    "utilisateur", "user", "client", "customer", "patient", "etudiant", "etudiante",
    "enseignant", "teacher", "produit", "product", "commande", "order", "projet",
    "project", "cours", "course", "lecon", "lecon", "examen", "exam", "note",
    "grade", "paiement", "payment", "carte", "card", "article", "message",
    "conversation", "ticket", "reservation", "evenement", "evenement", "tache",
    "task", "fichier", "file", "document", "inventaire", "stock", "employe",
    "employe", "membre", "member", "role", "permission", "facture", "invoice",
    "professeur", "seance", "avis", "profil", "disponibilite", "planning",
    "litige", "remboursement", "horaire", "creneau", "matiere", "demande",
    "notification", "offre", "candidat", "absence",
    "medecin", "docteur", "ordonnance", "medicament", "diagnostic",
    "rendez vous", "historique", "assurance", "mutuelle", "hopital",
    "clinique", "pharmacie", "traitement", "soin", "dossier",
}
EXTERNAL_KEYWORDS = {
    "api", "stripe", "paypal", "oauth", "sso", "google", "firebase", "aws",
    "s3", "webhook", "sms", "smtp", "openweather", "maps", "google maps",
    "tierce", "tiers", "third", "externe", "external", "carte bancaire",
    "iban", "virement", "mobile money", "orange money", "wave",
    "email", "mail", "twilio", "sendgrid", "mailgun", "onesignal",
    "whatsapp", "telegram", "supabase", "vercel", "netlify",
}
AUTH_KEYWORDS = {"authentification", "authentication", "login", "connexion", "se-connecter", "s'inscrire", "inscription"}


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", (text or "").lower())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def _kw_regex(keyword: str) -> str:
    # Tolère les pluriels français courants : paiement -> paiements, examen -> examens.
    return rf"(?<![a-z0-9]){re.escape(keyword)}(?:s|x|es)?(?![a-z0-9])"


def _has_any(text: str, keywords: set[str]) -> bool:
    return any(re.search(_kw_regex(k), text) for k in keywords)


def _count_matches(text: str, keywords: set[str]) -> int:
    return sum(1 for k in keywords if re.search(_kw_regex(k), text))


@dataclass
class FunctionPointCounts:
    ei: int = 0
    eo: int = 0
    eq: int = 0
    ilf: int = 0
    eif: int = 0

    @property
    def ufp(self) -> int:
        return 4 * self.ei + 5 * self.eo + 4 * self.eq + 10 * self.ilf + 7 * self.eif

    def as_dict(self) -> dict[str, int]:
        return {"EI": self.ei, "EO": self.eo, "EQ": self.eq, "ILF": self.ilf, "EIF": self.eif, "UFP": self.ufp}


@dataclass
class EffortEstimate:
    available: bool
    model_name: str
    function_points: dict[str, int]
    ufp: int
    effort_hours_min: float
    effort_hours_point: float
    effort_hours_max: float
    person_days_point: float
    weeks_point: float
    confidence: float
    warnings: list[str] = field(default_factory=list)
    team_size: int = 2


# --------------------------------------------------------------------------- #
# Extraction FP
# --------------------------------------------------------------------------- #
def _all_requirement_texts(req: ProjectRequirements) -> list[str]:
    texts = [req.project_name, req.summary]
    texts += [r.description for r in req.functional]
    texts += [r.description for r in req.non_functional]
    texts += [c.description for c in req.constraints]
    return [t for t in texts if t]


def _split_clauses(raw: str) -> list[str]:
    """Découpe une phrase en sous-actions (« créer X, rechercher Y et payer Z »)."""
    parts = re.split(r"[,;]|\bet\b|\bpuis\b", (raw or "").lower())
    return [p.strip() for p in parts if p.strip()]


def extract_function_points(req: ProjectRequirements, model: Optional[ArchitectureModel] = None) -> FunctionPointCounts:
    """Estime EI/EO/EQ/ILF/EIF avec des règles déterministes.

    C'est volontairement approximatif : chaque sous-action peut générer
    plusieurs types de points de fonction (ex. « publier et consulter » -> EI + EQ).
    """
    counts = FunctionPointCounts()
    functional_texts = [r.description for r in req.functional] or [req.summary]

    for raw in functional_texts:
        clauses = _split_clauses(raw)
        if not clauses and _norm(raw):
            clauses = [raw]
        fr_hit = False
        for clause in clauses:
            text = _norm(clause)
            if not text:
                continue
            added = False
            if _has_any(text, EI_KEYWORDS):
                counts.ei += 1
                added = True
            if _has_any(text, EO_KEYWORDS):
                counts.eo += 1
                added = True
            if _has_any(text, EQ_KEYWORDS):
                counts.eq += 1
                added = True
            if _has_any(text, AUTH_KEYWORDS):
                counts.eif += 1  # authentification = interface vers un référentiel d'identité
                added = True
            if added:
                fr_hit = True
        if not fr_hit and _norm(raw):
            counts.eq += 1  # besoin fonctionnel non classé -> on le traite comme une consultation

    # Fichiers internes : entités métier citées + composants de persistance.
    corpus = " ".join(_norm(t) for t in _all_requirement_texts(req))
    entity_hits = _count_matches(corpus, ENTITY_KEYWORDS)
    counts.ilf = int(min(15, max(1 if entity_hits else 0, entity_hits)))

    db_like = 0
    external_like = 0
    if model is not None:
        for comp in model.components:
            if comp.type in {ComponentType.DATABASE, ComponentType.STORAGE, ComponentType.CACHE}:
                db_like += 1
            if comp.type == ComponentType.EXTERNAL:
                external_like += 1
    counts.ilf = int(min(15, max(counts.ilf, db_like)))
    counts.eif += int(min(8, _count_matches(corpus, EXTERNAL_KEYWORDS) + external_like))

    return counts


def build_effort_features(counts: FunctionPointCounts) -> dict[str, float]:
    ufp = float(counts.ufp)
    return {
        "fp_ei": float(counts.ei),
        "fp_eo": float(counts.eo),
        "fp_eq": float(counts.eq),
        "fp_ilf": float(counts.ilf),
        "fp_eif": float(counts.eif),
        "log_ufp": float(np.log1p(ufp)),
    }


# --------------------------------------------------------------------------- #
# Prédiction
# --------------------------------------------------------------------------- #
@lru_cache(maxsize=1)
def _load_effort_model() -> Optional[dict]:
    if not EFFORT_MODEL_PATH.exists():
        return None
    try:
        return joblib.load(EFFORT_MODEL_PATH)
    except Exception as exc:  # modèle corrompu/incompatible : on dégrade proprement
        log.warning("Modèle d'effort indisponible : %s", exc)
        return None


@lru_cache(maxsize=1)
def _load_effort_size_model() -> Optional[dict]:
    if not EFFORT_SIZE_MODEL_PATH.exists():
        return None
    try:
        return joblib.load(EFFORT_SIZE_MODEL_PATH)
    except Exception as exc:
        log.warning("Modèle d'effort (taille) indisponible : %s", exc)
        return None


def _team_size(req: ProjectRequirements) -> int:
    # Priorité au nombre explicite (« 3 développeurs ») ; sinon niveau déduit.
    for c in req.constraints:
        if c.type == ConstraintType.TEAM:
            m = re.search(r"(\d+)", c.description)
            if m:
                return max(1, min(8, int(m.group(1))))
    ctx = extract_context(req)
    if ctx.team == "small":
        return 2
    if ctx.team == "large":
        return 5
    if ctx.team == "medium":
        return 3
    return 2


def _fallback_hours(ufp: int) -> tuple[float, float, float]:
    point = max(20.0, 25.0 + 1.8 * ufp)
    return point * 0.65, point, point * 1.45


def estimate_effort(model: ArchitectureModel) -> EffortEstimate:
    """Renvoie une estimation d'effort pour un ArchitectureModel complet."""
    counts = extract_function_points(model.requirements, model)
    warnings: list[str] = []
    if counts.ufp == 0:
        warnings.append("Aucun point de fonction détecté : estimation très incertaine.")
    if len(model.requirements.functional) <= 2:
        warnings.append("Périmètre fonctionnel faible : l'estimation peut être sous-évaluée.")
    if 0 < counts.ufp < CHINA_MIN_UFP:
        warnings.append(f"Projet plus petit que tous les projets d'entraînement ({counts.ufp} points de fonction, "
                        f"minimum {CHINA_MIN_UFP}) : estimation extrapolée.")
    team = _team_size(model.requirements)

    payload = _load_effort_model()
    if payload is None:
        lo, point, hi = _fallback_hours(counts.ufp)
        return EffortEstimate(
            available=False,
            model_name="fallback_rule",
            function_points=counts.as_dict(),
            ufp=counts.ufp,
            effort_hours_min=round(lo, 1),
            effort_hours_point=round(point, 1),
            effort_hours_max=round(hi, 1),
            person_days_point=round(point / 7, 1),
            weeks_point=round((point / 7) / team / 5, 1),
            confidence=0.30,
            warnings=warnings + ["Modèle ML non entraîné : estimation par règle de secours."],
            team_size=team,
        )

    features = build_effort_features(counts)
    X = pd.DataFrame([features])[payload["feature_names"]]
    pred_log = float(payload["model"].predict(X)[0])
    model_name = str(payload.get("model_name", "effort_model"))

    # Le modèle détaillé (China) sature pour les petits projets : on le complète
    # par le modèle taille-seule multi-sources, en moyennant en espace log.
    size_payload = _load_effort_size_model()
    if size_payload is not None:
        # Approximation assumée : ce modèle a appris sur des points de fonction AJUSTÉS
        # (facteur 0,65 à 1,35) ; on lui donne les points NON ajustés, faute de facteurs connus.
        Xs = pd.DataFrame([{"log_fp_size": float(np.log1p(counts.ufp))}])
        size_log = float(size_payload["model"].predict(Xs)[0])
        pred_log = 0.5 * pred_log + 0.5 * size_log
        model_name = f"{model_name}+size_ensemble"

    point = max(1.0, float(np.expm1(pred_log)))
    q10 = float(payload.get("residual_q10", -0.35))
    q90 = float(payload.get("residual_q90", 0.35))
    lo = max(1.0, float(np.expm1(pred_log + q10)))
    hi = max(point, float(np.expm1(pred_log + q90)))

    person_days = point / 7
    weeks = person_days / max(1, team) / 5
    confidence = 0.65 if counts.ufp > 0 else 0.35

    return EffortEstimate(
        available=True,
        model_name=model_name,
        function_points=counts.as_dict(),
        ufp=counts.ufp,
        effort_hours_min=round(lo, 1),
        effort_hours_point=round(point, 1),
        effort_hours_max=round(hi, 1),
        person_days_point=round(person_days, 1),
        weeks_point=round(weeks, 1),
        confidence=round(confidence, 2),
        warnings=warnings,
        team_size=team,
    )


def estimate_effort_from_model_dict(model_payload: dict, counts: FunctionPointCounts) -> EffortEstimate:
    """Variante utile pour les tests : injecte un payload de modèle."""
    features = build_effort_features(counts)
    X = pd.DataFrame([features])[model_payload["feature_names"]]
    pred_log = float(model_payload["model"].predict(X)[0])
    point = max(1.0, float(np.expm1(pred_log)))
    q10 = float(model_payload.get("residual_q10", -0.35))
    q90 = float(model_payload.get("residual_q90", 0.35))
    return EffortEstimate(
        available=True,
        model_name=str(model_payload.get("model_name", "test_model")),
        function_points=counts.as_dict(),
        ufp=counts.ufp,
        effort_hours_min=round(max(1.0, float(np.expm1(pred_log + q10))), 1),
        effort_hours_point=round(point, 1),
        effort_hours_max=round(max(point, float(np.expm1(pred_log + q90))), 1),
        person_days_point=round(point / 7, 1),
        weeks_point=round((point / 7) / 2 / 5, 1),
        confidence=0.65,
        warnings=[],
    )
