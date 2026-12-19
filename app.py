"""Interface Streamlit d'ArchMind AI.

Aucune logique métier ici : l'application appelle le pipeline (src/pipeline.py)
et met en forme le modèle d'architecture qu'il renvoie.
"""
import base64
import html
import json
import logging
import os
import re
import time
import zlib

import altair as alt
import pandas as pd
import streamlit as st

# --- IMPORTS DES MODULES DE L'ÉQUIPE ---
from config import settings
from src.pipeline import analyze, design, render
from src.generators.report_generator import generate_markdown_report
from src.ml import classifier as ml_classifier
from src.ml.effort_estimator import estimate_effort
from src.ml.paths import EFFORT_METRICS_PATH, METRICS_PATH, REPORTS_DIR

st.set_page_config(page_title="ArchMind AI", page_icon="🧠", layout="wide")

ML_MIN_CONFIDENCE = 0.60  # en dessous, la prédiction ML n'est ni un accord ni une alerte

# Mode d'affichage (variable ARCHMIND_MODE du fichier .env) :
#   client (par défaut) : version livrée au client, sans aucun détail technique
#                         (modèles, code Mermaid, métriques ML, temps de calcul…) ;
#   dev               : version complète pour l'équipe et la soutenance.
DEV = os.getenv("ARCHMIND_MODE", "client").strip().lower() == "dev"
log = logging.getLogger("archmind.app")

# Exemples de cahiers des charges proposés dans l'onglet 1
EXAMPLES = {
    "🎓 E-learning": (
        "Nous voulons une plateforme e-learning où les étudiants consultent des cours vidéo, passent des "
        "examens et suivent leur progression. Les enseignants publient des cours et consultent les résultats. "
        "Le système doit répondre en moins de 2 secondes. Nous sommes une petite équipe et le MVP doit sortir "
        "en 2 mois. Génère 2 diagrammes de séquence."
    ),
    "🛒 E-commerce": (
        "Nous développons une boutique en ligne : catalogue de produits, panier, paiement en ligne, suivi des "
        "commandes et espace administrateur pour gérer les stocks. Nous attendons 50 000 visiteurs par jour avec "
        "des pics pendant les soldes. Le site doit être disponible 99,9 % du temps. Équipe de 8 développeurs."
    ),
    "🏥 Rendez-vous médicaux": (
        "Application de prise de rendez-vous médicaux : les patients réservent un créneau, reçoivent des rappels "
        "par SMS et consultent leur historique. Les médecins gèrent leur agenda. Les données de santé doivent "
        "respecter le RGPD et être chiffrées. Budget limité, livraison en 3 mois."
    ),
}

# ==========================================
# THÈME : « blueprint » sombre, dégradé cyan → violet
# ==========================================
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@500&display=swap');

:root {
  --bg: #070b18;
  --surface: rgba(255,255,255,0.035);
  --surface-2: rgba(255,255,255,0.06);
  --border: rgba(148,163,184,0.16);
  --text: #e6ebf5;
  --muted: #94a3b8;
  --cyan: #22d3ee;
  --violet: #a78bfa;
  --pink: #f472b6;
  --green: #34d399;
  --amber: #fbbf24;
  --red: #f87171;
  --grad: linear-gradient(120deg, #22d3ee 0%, #818cf8 45%, #c084fc 75%, #f472b6 100%);
}

/* Fond : grille de plan d'architecte + halos lumineux qui dérivent */
.stApp {
  background:
    radial-gradient(900px 500px at 10% -10%, rgba(34,211,238,0.13), transparent 60%),
    radial-gradient(800px 500px at 100% 0%, rgba(167,139,250,0.14), transparent 60%),
    radial-gradient(700px 500px at 50% 110%, rgba(244,114,182,0.08), transparent 60%),
    var(--bg);
  color: var(--text);
  font-family: 'Inter', sans-serif;
}
.stApp::before {
  content: ""; position: fixed; inset: 0; pointer-events: none; z-index: 0;
  background-image:
    linear-gradient(rgba(148,163,184,0.06) 1px, transparent 1px),
    linear-gradient(90deg, rgba(148,163,184,0.06) 1px, transparent 1px);
  background-size: 44px 44px;
  mask-image: radial-gradient(ellipse at center, black 35%, transparent 80%);
  animation: grid-drift 40s linear infinite;
}
@keyframes grid-drift { from { background-position: 0 0, 0 0; } to { background-position: 44px 44px, 44px 44px; } }

header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 2.2rem; max-width: 1280px; }
h1, h2, h3, h4 { font-family: 'Space Grotesk', sans-serif !important; letter-spacing: -0.02em; color: var(--text); }

/* Animations d'apparition */
@keyframes fade-up { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; transform: none; } }
@keyframes shimmer { to { background-position: 200% center; } }
@keyframes pulse-dot { 0%,100% { box-shadow: 0 0 0 0 rgba(52,211,153,.55); } 50% { box-shadow: 0 0 0 6px rgba(52,211,153,0); } }
@keyframes flow { to { stroke-dashoffset: -24; } }
@keyframes glow { 0%,100% { opacity: .55; } 50% { opacity: 1; } }
.fade { animation: fade-up .6s ease both; }

/* Texte dégradé */
.grad-text {
  background: var(--grad); background-size: 200% auto;
  -webkit-background-clip: text; background-clip: text; color: transparent;
  animation: shimmer 6s linear infinite;
}

/* ---------- Accueil ---------- */
.hero { text-align: center; padding: 1.5rem 0 0.5rem; animation: fade-up .7s ease both; }
.eyebrow {
  display: inline-flex; align-items: center; gap: .5rem; padding: .35rem .9rem; border-radius: 999px;
  border: 1px solid var(--border); background: var(--surface); color: var(--muted);
  font-size: .82rem; letter-spacing: .04em;
}
.eyebrow .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--green); animation: pulse-dot 2s infinite; }
.hero h1 { font-size: clamp(2.8rem, 6vw, 4.6rem); margin: .9rem 0 .4rem; line-height: 1.05; }
.hero p.lead { color: var(--muted); font-size: 1.15rem; max-width: 720px; margin: 0 auto; }

.archviz { width: 100%; max-width: 860px; margin: 1.4rem auto .4rem; display: block; }
.archviz .edge { stroke: url(#edgeGrad); stroke-width: 1.6; fill: none; stroke-dasharray: 6 6; animation: flow 1.2s linear infinite; }
.archviz .node rect { fill: rgba(15,23,42,.85); stroke: rgba(148,163,184,.35); stroke-width: 1; }
.archviz .node text { fill: #cbd5e1; font: 500 12px 'Inter', sans-serif; text-anchor: middle; }
.archviz .node .ic { font-size: 14px; }
.archviz .halo { animation: glow 3s ease-in-out infinite; }

.steps { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; margin: 1.6rem 0 1.2rem; }
@media (max-width: 900px) { .steps { grid-template-columns: repeat(2, 1fr); } }
.step {
  position: relative; padding: 1.3rem 1.2rem 1.2rem; border-radius: 18px;
  background: var(--surface); border: 1px solid var(--border); backdrop-filter: blur(8px);
  transition: transform .25s ease, border-color .25s ease, box-shadow .25s ease;
  animation: fade-up .6s ease both;
}
.step:nth-child(1) { animation-delay: .10s; } .step:nth-child(2) { animation-delay: .20s; }
.step:nth-child(3) { animation-delay: .30s; } .step:nth-child(4) { animation-delay: .40s; }
.step:hover { transform: translateY(-6px); border-color: rgba(129,140,248,.55); box-shadow: 0 18px 40px -18px rgba(129,140,248,.55); }
.step::before {
  content: ""; position: absolute; inset: 0 0 auto 0; height: 3px; border-radius: 18px 18px 0 0;
  background: var(--grad); opacity: .85;
}
.step .num { font: 600 .78rem 'JetBrains Mono', monospace; color: var(--violet); letter-spacing: .08em; }
.step .ico { font-size: 1.7rem; margin: .35rem 0 .2rem; }
.step h3 { font-size: 1.15rem; margin: .2rem 0 .35rem; }
.step p { color: var(--muted); font-size: .92rem; margin: 0; line-height: 1.5; }

.stats { display: flex; justify-content: center; flex-wrap: wrap; gap: 2.4rem; margin: .6rem 0 1.6rem; animation: fade-up .8s ease .45s both; }
.stat { text-align: center; }
.stat b { display: block; font: 700 1.9rem 'Space Grotesk', sans-serif; }
.stat span { color: var(--muted); font-size: .85rem; }

/* ---------- Boutons ---------- */
.stButton > button, .stDownloadButton > button {
  border-radius: 12px; border: 1px solid var(--border); background: var(--surface-2); color: var(--text);
  transition: all .2s ease; font-weight: 500;
}
.stButton > button:hover, .stDownloadButton > button:hover { border-color: var(--violet); color: #fff; transform: translateY(-1px); }
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {
  background: linear-gradient(120deg, #06b6d4, #6366f1 55%, #a855f7); border: none; color: #fff;
  box-shadow: 0 10px 30px -10px rgba(99,102,241,.8); font-weight: 600; padding: .6rem 1.2rem;
}
.stButton > button[kind="primary"]:hover, .stDownloadButton > button[kind="primary"]:hover {
  box-shadow: 0 14px 40px -10px rgba(168,85,247,.9); filter: brightness(1.08);
}

/* ---------- Onglets façon « pilules » ---------- */
.stTabs [data-baseweb="tab-list"] {
  gap: .35rem; background: var(--surface); border: 1px solid var(--border); padding: .35rem; border-radius: 14px;
}
.stTabs [data-baseweb="tab"] { border-radius: 10px; padding: .45rem .9rem; color: var(--muted); height: auto; }
.stTabs [aria-selected="true"] { background: linear-gradient(120deg, rgba(34,211,238,.16), rgba(167,139,250,.22)); color: #fff !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }

/* ---------- Champs ---------- */
.stTextArea [data-baseweb="textarea"], .stTextInput [data-baseweb="input"], [data-baseweb="base-input"] {
  background: rgba(15,23,42,.7) !important; border-radius: 14px !important; border-color: var(--border) !important;
}
.stTextArea textarea, .stTextInput input {
  background: rgba(15,23,42,.7) !important; border-radius: 14px !important; border: 1px solid var(--border) !important;
  color: var(--text) !important; font-size: 1rem;
}
.stTextArea textarea:focus, .stTextInput input:focus { border-color: var(--violet) !important; box-shadow: 0 0 0 3px rgba(167,139,250,.18) !important; }

/* ---------- Barre latérale ---------- */
section[data-testid="stSidebar"] { background: rgba(8,12,26,.92); border-right: 1px solid var(--border); }
.side-brand { font: 700 1.45rem 'Space Grotesk', sans-serif; margin-bottom: .2rem; }
.side-sub { color: var(--muted); font-size: .82rem; margin-bottom: 1rem; }
.pipe { list-style: none; padding: 0; margin: .4rem 0 1rem; }
.pipe li { position: relative; padding: 0 0 1rem 1.9rem; color: var(--muted); font-size: .9rem; }
.pipe li::before {
  content: ""; position: absolute; left: .45rem; top: 1.2rem; bottom: 0; width: 2px; background: var(--border);
}
.pipe li:last-child::before { display: none; }
.pipe li .b {
  position: absolute; left: 0; top: .1rem; width: 1.05rem; height: 1.05rem; border-radius: 50%;
  border: 2px solid rgba(148,163,184,.45); background: var(--bg);
}
.pipe li.done { color: var(--text); }
.pipe li.done .b { border: none; background: var(--grad); box-shadow: 0 0 12px rgba(129,140,248,.7); }
.pipe li.done::before { background: linear-gradient(var(--violet), rgba(167,139,250,.2)); }
.engine { padding: .8rem .9rem; border-radius: 14px; background: var(--surface); border: 1px solid var(--border); font-size: .84rem; }
.engine b { color: var(--text); font-weight: 500; }
.engine div { display: flex; justify-content: space-between; gap: .5rem; padding: .18rem 0; }
.engine span { color: var(--muted); }
.engine code { font-family: 'JetBrains Mono', monospace; font-size: .78rem; color: var(--cyan); background: none; }
.live { display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: var(--green); animation: pulse-dot 2s infinite; margin-right: .35rem; }
.off { background: var(--red); animation: none; }

/* ---------- Cartes et badges ---------- */
.card {
  background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 1rem 1.1rem;
  transition: border-color .2s ease, transform .2s ease; animation: fade-up .5s ease both; height: 100%;
}
.card:hover { border-color: rgba(129,140,248,.45); transform: translateY(-2px); }
.card h4 { margin: .1rem 0 .4rem; font-size: 1.02rem; }
.card p { color: var(--muted); margin: 0; font-size: .9rem; line-height: 1.5; }
.grid { display: grid; gap: .8rem; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); margin: .4rem 0 1rem; }
.rid { font: 500 .78rem 'JetBrains Mono', monospace; color: var(--cyan); }
.chip {
  display: inline-block; padding: .14rem .55rem; margin: .15rem .25rem .15rem 0; border-radius: 999px;
  font-size: .75rem; border: 1px solid var(--border); background: var(--surface-2); color: #cbd5e1;
}
.chip.must { color: #fecaca; border-color: rgba(248,113,113,.45); background: rgba(248,113,113,.1); }
.chip.should { color: #fde68a; border-color: rgba(251,191,36,.45); background: rgba(251,191,36,.1); }
.chip.could { color: #a7f3d0; border-color: rgba(52,211,153,.45); background: rgba(52,211,153,.1); }
.chip.wont { color: var(--muted); }
.chip.tech { color: #a5f3fc; border-color: rgba(34,211,238,.4); background: rgba(34,211,238,.08); }
.chip.cat { color: #ddd6fe; border-color: rgba(167,139,250,.45); background: rgba(167,139,250,.1); }

.kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: .8rem; margin: .4rem 0 1.2rem; }
@media (max-width: 900px) { .kpis { grid-template-columns: repeat(2, 1fr); } }
.kpi {
  padding: 1rem 1.1rem; border-radius: 16px; background: var(--surface); border: 1px solid var(--border);
  position: relative; overflow: hidden; animation: fade-up .5s ease both;
}
.kpi::after { content: ""; position: absolute; right: -30px; top: -30px; width: 90px; height: 90px; border-radius: 50%; background: var(--grad); opacity: .14; filter: blur(4px); }
.kpi b { font: 700 1.9rem 'Space Grotesk', sans-serif; display: block; }
.kpi span { color: var(--muted); font-size: .84rem; }

.winner {
  padding: 1.4rem 1.5rem; border-radius: 20px; position: relative; overflow: hidden; margin-bottom: 1rem;
  background: linear-gradient(135deg, rgba(34,211,238,.12), rgba(167,139,250,.14) 60%, rgba(244,114,182,.10));
  border: 1px solid rgba(167,139,250,.4); animation: fade-up .6s ease both;
}
.winner .lbl { color: var(--muted); font-size: .8rem; letter-spacing: .1em; text-transform: uppercase; }
.winner h2 { margin: .25rem 0 .5rem; font-size: 2rem; }
.winner p { color: #cbd5e1; margin: 0; line-height: 1.55; }
.score-ring { position: absolute; right: 1.5rem; top: 1.2rem; text-align: center; }
.score-ring b { font: 700 2.2rem 'Space Grotesk', sans-serif; display: block; }
.score-ring span { color: var(--muted); font-size: .78rem; }

.clarif { margin: .9rem 0 .35rem; padding-left: .8rem; border-left: 3px solid var(--violet); animation: fade-up .4s ease both; }
.clarif h4 { margin: .15rem 0 .2rem; font-size: 1rem; }
.clarif p { margin: 0; color: var(--muted); font-size: .86rem; }
.answer { display: flex; flex-direction: column; gap: .15rem; padding: .55rem .8rem; margin: .35rem 0;
  border-radius: 12px; border: 1px solid rgba(52,211,153,.35); background: rgba(52,211,153,.06); }
.answer b { font-weight: 500; font-size: .88rem; color: var(--text); }
.answer span { color: #a7f3d0; font-size: .9rem; }
.issue { padding: .6rem .9rem; border-radius: 12px; margin: .35rem 0; border: 1px solid var(--border); background: var(--surface); font-size: .92rem; }
.issue.error { border-color: rgba(248,113,113,.5); background: rgba(248,113,113,.08); }
.issue.warning { border-color: rgba(251,191,36,.5); background: rgba(251,191,36,.08); }
.issue.info { border-color: rgba(34,211,238,.4); background: rgba(34,211,238,.06); }

.empty {
  text-align: center; padding: 3rem 1rem; border: 1px dashed var(--border); border-radius: 18px; color: var(--muted);
  animation: fade-up .5s ease both;
}
.empty .big { font-size: 2.4rem; }

.result {
  padding: 1rem 1.2rem; border-radius: 16px; border: 1px solid rgba(167,139,250,.45);
  background: linear-gradient(135deg, rgba(34,211,238,.08), rgba(167,139,250,.12)); animation: fade-up .4s ease both;
}
.bar { height: 8px; border-radius: 999px; background: rgba(148,163,184,.15); overflow: hidden; margin: .25rem 0 .6rem; }
.bar i { display: block; height: 100%; border-radius: 999px; background: var(--grad); animation: grow .8s ease both; transform-origin: left; }
@keyframes grow { from { transform: scaleX(0); } to { transform: scaleX(1); } }

.page-head { display: flex; align-items: center; justify-content: space-between; gap: 1rem; margin-bottom: .8rem; flex-wrap: wrap; }
.page-head h2 { margin: 0; font-size: 1.6rem; }

[data-testid="stExpander"] { border: 1px solid var(--border) !important; border-radius: 14px !important; background: var(--surface); }
[data-testid="stDataFrame"], [data-testid="stTable"] { border-radius: 14px; overflow: hidden; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ==========================================
# OUTILS D'AFFICHAGE
# ==========================================
def esc(value) -> str:
    return html.escape(str(value))


def show_html(*parts: str) -> None:
    """Affiche du HTML ; les morceaux sont collés sans saut de ligne (Markdown y verrait du code)."""
    st.markdown("".join(parts), unsafe_allow_html=True)


def pretty(value: str) -> str:
    return value.replace("_", " ").title()


def empty_state(text: str = "Analysez d'abord un projet dans l'onglet 1.") -> None:
    show_html('<div class="empty"><div class="big">🧭</div><p>', esc(text), "</p></div>")


def afficher_diagramme_mermaid(code_mermaid, key: str):
    """Rend le code Mermaid en SVG via l'API Kroki.io (encodage deflate + base64)."""
    try:
        st.image(kroki_url(code_mermaid), use_container_width=True)
    except Exception as e:
        log.warning("Diagramme non affiché : %s", e)
        st.error("Le diagramme n'a pas pu être affiché. Vérifiez la connexion Internet.")
    if not DEV:
        st.link_button("⬇️ Ouvrir l'image du diagramme (SVG)", kroki_url(code_mermaid))
        return
    with st.expander("Code Mermaid"):
        st.code(code_mermaid, language="mermaid")
        st.download_button("⬇️ Télécharger (.mmd)", code_mermaid, file_name=f"{key}.mmd",
                           mime="text/plain", key=f"dl_{key}")


@st.cache_data
def load_metrics():
    return json.loads(METRICS_PATH.read_text(encoding="utf-8")) if METRICS_PATH.exists() else None


@st.cache_data
def catalog_counts():
    from config.settings import CATALOG_DIR
    counts = {}
    for name in ("architectures", "components", "technologies"):
        try:
            counts[name] = len(json.loads((CATALOG_DIR / f"{name}.json").read_text(encoding="utf-8")))
        except Exception:
            counts[name] = "–"
    return counts


def ml_status(c) -> str:
    if c.alert:
        return "⚠️ Alerte"
    if c.confidence < ML_MIN_CONFIDENCE or not c.agrees_with_llm:
        return "❔ ML incertain"
    return "✅ Accord"


def client_text(text: str) -> str:
    """Retire d'un texte les mentions internes (modèle ML, moteur de règles) pour la version client."""
    if DEV:
        return text
    kept = [part for part in text.split(" ; ") if "modèle ML" not in part]
    text = " ; ".join(kept)
    text = text.replace("du moteur de règles", "de l'analyse des contraintes")
    text = text.replace("Le moteur de règles recommandait", "L'analyse des contraintes recommandait")
    return text


def client_report(report: str) -> str:
    """Version client du rapport : sans section ML, sections renumérotées."""
    if DEV:
        return report
    head, *sections = report.split("\n## ")
    kept = [sec for sec in sections
            if not re.match(r"\d+\.\s*Second avis", sec)]
    renumbered = [re.sub(r"^\d+\.", f"{i}.", sec, count=1) for i, sec in enumerate(kept, 1)]
    lines = "\n## ".join([head, *renumbered]).splitlines()
    technical = re.compile(r"modèle ml|points de fonction", re.I)
    kept_lines = [line for line in lines
                  if not technical.search(line) or (" ; " in line and "modèle ML" in line and "points de fonction" not in line)]
    return "\n".join(client_text(line) for line in kept_lines) + "\n"


def kroki_url(code_mermaid: str) -> str:
    encoded = base64.urlsafe_b64encode(zlib.compress(code_mermaid.encode("utf-8"), 9)).decode("ascii")
    return f"https://kroki.io/mermaid/svg/{encoded}"


MERMAID_BLOCK = re.compile(r"^### (?P<title>[^\n]+)\n```mermaid\n(?P<code>.*?)\n```", re.M | re.S)


def report_with_diagrams(report: str) -> str:
    """Remplace le code Mermaid du rapport par les images des diagrammes (rendues par Kroki)."""
    def to_image(match: re.Match) -> str:
        title = match["title"].strip()
        return f"### {title}\n\n![{title}]({kroki_url(match['code'])})"
    return MERMAID_BLOCK.sub(to_image, report)


# Exemples de réponse affichés dans les champs de clarification (repérés par un mot de la question)
ANSWER_EXAMPLES = (
    ("conformité", "Ex : RGPD, données de santé hébergées en France"),
    ("utilisateurs", "Ex : 5 000 utilisateurs, dont 300 en simultané"),
    ("volume", "Ex : 2 000 vidéos de 500 Mo, +20 % par an"),
    ("plateformes", "Ex : web et mobile (Android, iOS)"),
    ("équipe", "Ex : 3 développeurs juniors en Python"),
    ("délai", "Ex : MVP en 3 mois"),
    ("budget", "Ex : budget limité, 200 € par mois d'hébergement"),
    ("hébergée", "Ex : cloud (AWS ou Azure)"),
)


def answer_placeholder(question: str) -> str:
    lowered = question.lower()
    return next((example for word, example in ANSWER_EXAMPLES if word in lowered), "Votre réponse")


def run_analysis(description: str, answers: dict[str, str]) -> None:
    """Analyse complète (besoins, architecture, diagrammes, effort) avec suivi en direct.

    `answers` = réponses aux questions de clarification ({question: réponse}), réinjectées
    dans l'analyse par `analyze(description, answers)`.
    """
    with st.status("L'agent analyse votre projet…", expanded=True) as status:
        t0 = time.time()
        if answers:
            st.write(f"📝 Prise en compte de {len(answers)} réponse(s) de clarification…")
        st.write("🤖 Extraction des besoins par le LLM et second avis du classifieur ML…" if DEV
                 else "🤖 Lecture de votre description et extraction des besoins…")
        requirements = analyze(description, answers or None)
        t1 = time.time()
        st.write(f"✅ {len(requirements.functional)} besoin(s) fonctionnel(s), "
                 f"{len(requirements.non_functional)} non fonctionnel(s)"
                 + (f" — {t1 - t0:.0f} s" if DEV else ""))
        st.write("🏗️ Choix du style, des composants, comparaison et validation…")
        designed = design(requirements)
        st.write("🗺️ Génération des diagrammes…")
        model = render(designed)
        st.write("⏱️ Estimation de l'effort de développement…")
        try:
            effort = estimate_effort(model)
        except Exception:  # l'estimation est un bonus : elle ne bloque jamais l'analyse
            log.exception("Estimation d'effort impossible")
            effort = None
        t2 = time.time()
        status.update(label=f"Architecture générée en {t2 - t0:.0f} s" if DEV else "Architecture générée",
                      state="complete", expanded=False)
    st.session_state.model = model
    st.session_state.effort = effort
    st.session_state.analyzed_description = description
    st.session_state.answers = dict(answers)
    st.session_state.timings = {"Analyse": t1 - t0, "Conception": t2 - t1}


COMPONENT_ICONS = {
    "frontend": "🖥️", "backend": "⚙️", "auth": "🔐", "database": "🗄️", "storage": "📦", "module": "🧩",
    "service": "🔷", "gateway": "🚪", "cache": "⚡", "message_broker": "📨", "external": "🌐",
}
PRIORITY_FR = {"must": "indispensable", "should": "important", "could": "souhaitable", "wont": "hors périmètre"}
NFR_FR = {
    "security": "sécurité", "performance": "performance", "scalability": "scalabilité", "availability": "disponibilité",
    "maintainability": "maintenabilité", "usability": "ergonomie", "cost": "coût", "compliance": "conformité",
}
CONSTRAINT_FR = {"team": "équipe", "deadline": "délai", "budget": "budget", "volume": "volume",
                 "technical": "technique", "regulatory": "réglementaire", "other": "autre"}

NFR_ICONS = {
    "security": "🔐", "performance": "⚡", "scalability": "📈", "availability": "🛡️",
    "maintainability": "🛠️", "usability": "🎨", "cost": "💰", "compliance": "⚖️",
}

# Schéma animé de l'accueil : une petite architecture dont les flux circulent
ARCH_SVG = (
    '<svg class="archviz" viewBox="0 0 860 210" xmlns="http://www.w3.org/2000/svg">'
    '<defs><linearGradient id="edgeGrad" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="860" y2="0"><stop offset="0" stop-color="#22d3ee"/>'
    '<stop offset="1" stop-color="#c084fc"/></linearGradient>'
    '<radialGradient id="haloG"><stop offset="0" stop-color="#818cf8" stop-opacity=".55"/>'
    '<stop offset="1" stop-color="#818cf8" stop-opacity="0"/></radialGradient></defs>'
    '<circle class="halo" cx="430" cy="105" r="80" fill="url(#haloG)"/>'
    '<path class="edge" d="M120 105 H250"/>'
    '<path class="edge" d="M370 105 H490"/>'
    '<path class="edge" d="M610 105 C650 105 650 40 700 40"/>'
    '<path class="edge" d="M610 105 H700"/>'
    '<path class="edge" d="M610 105 C650 105 650 170 700 170"/>'
    '<path class="edge" d="M430 125 V160 H310"/>'
    '<g class="node"><rect x="20" y="82" width="100" height="46" rx="12"/><text x="70" y="110">👤 Utilisateur</text></g>'
    '<g class="node"><rect x="250" y="82" width="120" height="46" rx="12"/><text x="310" y="110">🖥️ Frontend</text></g>'
    '<g class="node"><rect x="490" y="78" width="120" height="54" rx="12" style="stroke:#a78bfa"/>'
    '<text x="550" y="102">🧠 ArchMind</text><text x="550" y="120" style="fill:#94a3b8;font-size:10px">agent d\'architecture</text></g>'
    '<g class="node"><rect x="700" y="18" width="140" height="44" rx="12"/><text x="770" y="45">🗄️ Base de données</text></g>'
    '<g class="node"><rect x="700" y="83" width="140" height="44" rx="12"/><text x="770" y="110">⚡ Cache</text></g>'
    '<g class="node"><rect x="700" y="148" width="140" height="44" rx="12"/><text x="770" y="175">📨 File de messages</text></g>'
    '<g class="node"><rect x="190" y="142" width="120" height="38" rx="12" style="stroke:#22d3ee"/>'
    '<text x="250" y="166">📊 Diagrammes</text></g>'
    "</svg>"
)


# --- INITIALISATION DE LA MÉMOIRE ---
st.session_state.setdefault("started", False)
st.session_state.setdefault("model", None)
st.session_state.setdefault("description", "")
st.session_state.setdefault("timings", {})
st.session_state.setdefault("effort", None)
st.session_state.setdefault("answers", {})               # réponses aux questions de clarification
st.session_state.setdefault("analyzed_description", "")  # description réellement analysée
_done = st.session_state.pop("just_done", None)
if _done == "answers":
    st.toast("Analyse mise à jour avec vos réponses.", icon="🔄")
elif _done:
    st.toast("Architecture prête : parcourez les onglets suivants.", icon="✅")


# ==========================================
# 1. PAGE D'ACCUEIL
# ==========================================
if not st.session_state.started:
    metrics = load_metrics()
    counts = catalog_counts()
    n_req = metrics["modele_deploye"]["donnees"]["total_entrainement_final"] if metrics else "–"

    show_html(
        '<div class="hero">',
        '<span class="eyebrow"><span class="dot"></span>Agent intelligent d\'aide à la conception d\'architecture logicielle</span>',
        '<h1><span class="grad-text">ArchMind AI</span></h1>',
        '<p class="lead">Décrivez votre projet en langage naturel : l\'agent extrait les besoins, compare les styles '
        "architecturaux, choisit les composants et dessine les diagrammes.</p>",
        "</div>",
        ARCH_SVG,
    )
    show_html(
        '<div class="steps">',
        '<div class="step"><div class="num">ÉTAPE 01</div><div class="ico">🤖</div><h3>Analyse IA</h3>',
        ("<p>Un LLM local extrait les besoins fonctionnels, non fonctionnels et les contraintes.</p></div>" if DEV else
         "<p>L'agent comprend votre description et en extrait les besoins et les contraintes.</p></div>"),
        ('<div class="step"><div class="num">ÉTAPE 02</div><div class="ico">🧪</div><h3>Machine Learning</h3>'
         "<p>Un classifieur entraîné sur des exigences réelles donne un second avis sur chaque besoin.</p></div>" if DEV else
         '<div class="step"><div class="num">ÉTAPE 02</div><div class="ico">✅</div><h3>Vérification</h3>'
         "<p>Chaque besoin est contrôlé une seconde fois pour repérer ce qui mérite votre attention.</p></div>"),
        '<div class="step"><div class="num">ÉTAPE 03</div><div class="ico">🏗️</div><h3>Architecture</h3>'
        "<p>Monolithe, monolithe modulaire ou microservices : comparaison chiffrée et justifiée.</p></div>",
        '<div class="step"><div class="num">ÉTAPE 04</div><div class="ico">📊</div><h3>Visualisation</h3>'
        "<p>Diagrammes C4, UML de composants et de séquence, rapport téléchargeable.</p></div>",
        "</div>",
    )
    show_html(
        '<div class="stats">',
        f'<div class="stat"><b class="grad-text">{counts["architectures"]}</b><span>styles d\'architecture</span></div>',
        f'<div class="stat"><b class="grad-text">{counts["components"]}</b><span>composants au catalogue</span></div>',
        f'<div class="stat"><b class="grad-text">{counts["technologies"]}</b><span>technologies</span></div>',
        (f'<div class="stat"><b class="grad-text">{n_req}</b><span>exigences d\'entraînement ML</span></div>' if DEV else
         '<div class="stat"><b class="grad-text">5</b><span>critères de comparaison</span></div>'),
        "</div>",
    )
    _, col_btn, _ = st.columns([1.3, 1, 1.3])
    with col_btn:
        if st.button("🚀 Commencer la conception", type="primary", use_container_width=True):
            st.session_state.started = True
            st.rerun()

# ==========================================
# 2. APPLICATION PRINCIPALE
# ==========================================
else:
    model = st.session_state.model

    with st.sidebar:
        show_html('<div class="side-brand">🧠 <span class="grad-text">ArchMind AI</span></div>',
                  '<div class="side-sub">Agent de conception d\'architecture</div>')
        steps = [
            ("Description du projet", bool(st.session_state.description.strip())),
            ("Besoins extraits (LLM)" if DEV else "Analyse des besoins", model is not None),
            ("Précisions apportées (facultatif)", bool(st.session_state.answers)),
            ("Second avis ML" if DEV else "Vérification des besoins", bool(model and model.requirements.ml_classification)),
            ("Architecture et comparaison", bool(model and model.style)),
            ("Diagrammes et rapport", bool(model and model.diagrams.component)),
        ]
        show_html('<ul class="pipe">',
                  *(f'<li class="{"done" if ok else ""}"><span class="b"></span>{esc(label)}</li>' for label, ok in steps),
                  "</ul>")
        ml_ok = ml_classifier.is_available()
        if DEV:  # détails techniques : réservés à l'équipe
            show_html(
                '<div class="engine">',
                f'<div><span>LLM</span><code>{esc(settings.LLM_MODEL)}</code></div>',
                f'<div><span>Fournisseur</span><code>{esc(settings.LLM_PROVIDER)}</code></div>',
                f'<div><span>Classifieur ML</span><b><i class="live{"" if ml_ok else " off"}"></i>'
                f'{"prêt" if ml_ok else "absent"}</b></div>',
                *(f'<div><span>{esc(k)}</span><code>{v:.0f} s</code></div>'
                  for k, v in st.session_state.timings.items()),
                "</div>",
            )
        st.write("")
        if st.button("🏠 Retour à l'accueil", use_container_width=True):
            st.session_state.started = False
            st.session_state.model = None
            st.session_state.effort = None
            st.session_state.answers = {}
            st.session_state.analyzed_description = ""
            st.session_state.timings = {}
            st.rerun()

    if model:
        show_html(
            '<div class="page-head fade"><h2>', esc(model.requirements.project_name), "</h2><div>",
            f'<span class="chip cat">🏗️ {esc(pretty(model.style.name.value)) if model.style else "–"}</span>',
            f'<span class="chip">{len(model.components)} composants</span>',
            f'<span class="chip">{len(model.requirements.functional) + len(model.requirements.non_functional)} besoins</span>',
            "</div></div>",
        )

    tabs = st.tabs(["✍️ Description", "🔍 Analyse des besoins", "🏗️ Architecture", "🗺️ Diagrammes", "📄 Rapport"]
                   + (["🧪 Modèle ML"] if DEV else []))
    tab1, tab2, tab3, tab4, tab5 = tabs[:5]
    tab6 = tabs[5] if DEV else None

    # --- ONGLET 1 : DESCRIPTION ---
    with tab1:
        left, right = st.columns([1.7, 1], gap="large")
        with left:
            st.subheader("Décrivez votre projet")
            st.caption("Exemples prêts à l'emploi :")
            ex_cols = st.columns(len(EXAMPLES))
            for col, (label, text) in zip(ex_cols, EXAMPLES.items()):
                col.button(label, use_container_width=True, on_click=st.session_state.__setitem__,
                           args=("description", text))
            user_input = st.text_area(
                "Langage naturel", key="description", height=220, label_visibility="collapsed",
                placeholder="Ex : Je souhaite développer une plateforme e-learning pour 5 000 étudiants…",
            )
            words = len(user_input.split())
            st.caption(f"{words} mot(s) · plus la description est précise (utilisateurs, volume, budget, délai, "
                       "contraintes), plus l'architecture sera pertinente.")
            launch = st.button("✨ Analyser et générer l'architecture", type="primary", use_container_width=True)
        with right:
            st.subheader("Ce que l'agent produit")
            show_html(
                '<div class="card"><p>',
                "🔍 Besoins fonctionnels et non fonctionnels<br>",
                ("🧪 Second avis du classifieur ML<br>" if DEV else "✅ Vérification de chaque besoin<br>"),
                "⚖️ Comparaison de 3 styles sur 5 critères<br>",
                "🧩 Composants et technologies justifiés<br>",
                "🗺️ Diagrammes C4, composants et séquence<br>",
                "📄 Rapport Markdown téléchargeable",
                "</p></div>",
            )
            st.write("")
            show_html('<div class="card"><h4>💡 Astuce</h4><p>Précisez la taille de l\'équipe, le délai et le volume '
                      "d'utilisateurs : ces informations orientent directement le choix du style. Ajoutez par exemple "
                      "« génère 2 diagrammes de séquence ».</p></div>")

        if launch:
            if user_input.strip():
                try:
                    run_analysis(user_input, {})  # nouvelle description : on repart sans réponses
                    st.session_state.just_done = True
                    st.rerun()
                except Exception as e:
                    log.exception("Échec de l'analyse")
                    st.error(f"Une erreur est survenue : {e}" if DEV else
                             "L'analyse n'a pas pu aboutir. Réessayez dans un instant ; si le problème persiste, "
                             "contactez l'équipe ArchMind.")
            else:
                st.warning("Veuillez entrer une description.")

        if model and model.requirements.questions:
            n = len(model.requirements.questions)
            st.info(f"💬 L'agent a {n} question(s) pour affiner l'architecture : répondez-y dans l'onglet "
                    "**Analyse des besoins**, section « Questions de clarification ».")

    # --- ONGLET 2 : BESOINS ---
    with tab2:
        if model:
            req = model.requirements
            ml_items = req.ml_classification
            confident_agree = sum(ml_status(c) == "✅ Accord" for c in ml_items)
            show_html(
                '<div class="kpis">',
                f'<div class="kpi"><b>{len(req.functional)}</b><span>besoins fonctionnels</span></div>',
                f'<div class="kpi"><b>{len(req.non_functional)}</b><span>besoins non fonctionnels</span></div>',
                f'<div class="kpi"><b>{len(req.constraints)}</b><span>contraintes</span></div>',
                (f'<div class="kpi"><b class="grad-text">{confident_agree}/{len(ml_items) or "–"}</b>'
                 "<span>accords fiables LLM / ML</span></div>" if DEV else
                 f'<div class="kpi"><b class="grad-text">{len(req.questions) or len(req.missing_info)}</b><span>points à préciser</span></div>'),
                "</div>",
            )
            show_html('<div class="card"><p><b style="color:#e6ebf5">Résumé :</b> ', esc(req.summary), "</p></div>")

            st.subheader("Besoins fonctionnels")
            show_html('<div class="grid">', *(
                f'<div class="card"><span class="rid">{esc(r.id)}</span><h4>{esc(r.description)}</h4>'
                f'<span class="chip {r.priority.value}">{esc(PRIORITY_FR.get(r.priority.value, r.priority.value))}</span></div>'
                for r in req.functional), "</div>")

            if req.non_functional:
                st.subheader("Besoins non fonctionnels")
                show_html('<div class="grid">', *(
                    f'<div class="card"><span class="rid">{esc(r.id)}</span><h4>{esc(r.description)}</h4>'
                    f'<span class="chip cat">{NFR_ICONS.get(r.category.value, "•")} {esc(NFR_FR.get(r.category.value, r.category.value))}</span>'
                    f'<span class="chip {r.priority.value}">{esc(PRIORITY_FR.get(r.priority.value, r.priority.value))}</span></div>'
                    for r in req.non_functional), "</div>")

            if req.constraints:
                st.subheader("Contraintes")
                show_html(*(f'<span class="chip">📌 {esc(CONSTRAINT_FR.get(c.type.value, c.type.value))} · {esc(c.description)}</span>'
                            for c in req.constraints))

            answers = st.session_state.answers
            if req.questions or answers:
                st.subheader("Questions de clarification")
                if req.questions:
                    st.caption(f"L'agent a dû faire {len(req.missing_info) or len(req.questions)} hypothèse(s). "
                               "Répondez à celles que vous connaissez (les autres peuvent rester vides), "
                               "puis relancez : l'architecture sera recalculée avec vos réponses.")
                    with st.form("clarification_form", border=False):
                        new_answers = {}
                        for i, q in enumerate(req.questions, 1):
                            show_html('<div class="clarif"><span class="rid">QUESTION ', f"{i}/{len(req.questions)}",
                                      f"</span><h4>{esc(q.question)}</h4><p>💡 {esc(q.reason)}</p></div>")
                            new_answers[q.question] = st.text_input(
                                q.question, key=f"clarif_{zlib.crc32(q.question.encode())}",
                                placeholder=answer_placeholder(q.question), label_visibility="collapsed")
                        c_btn, c_note = st.columns([1.3, 2])
                        submitted = c_btn.form_submit_button("🔄 Relancer l'analyse avec mes réponses",
                                                             type="primary", use_container_width=True)
                        c_note.caption("Vous pouvez répondre « je ne sais pas » : "
                                       "la question ne sera plus posée et l'agent gardera son hypothèse.")
                    if submitted:
                        filled = {q: a.strip() for q, a in new_answers.items() if a and a.strip()}
                        if not filled:
                            st.warning("Répondez à au moins une question avant de relancer.")
                        else:
                            try:
                                run_analysis(st.session_state.analyzed_description, {**answers, **filled})
                                st.session_state.just_done = "answers"
                                st.rerun()
                            except Exception as e:
                                log.exception("Échec de la relance avec les réponses")
                                st.error(f"Une erreur est survenue : {e}" if DEV else
                                         "La relance n'a pas pu aboutir. Réessayez dans un instant.")
                else:
                    st.success("Toutes les informations nécessaires sont maintenant connues.")
                if answers:
                    with st.expander(f"✅ Réponses déjà prises en compte ({len(answers)})", expanded=not req.questions):
                        show_html(*(f'<div class="answer"><b>{esc(q)}</b><span>{esc(a)}</span></div>'
                                    for q, a in answers.items()))

            if DEV:
                st.subheader("Second avis du modèle de Machine Learning")
                if ml_items:
                    llm_view = {r.id: "Fonctionnel" for r in req.functional}
                    llm_view.update({r.id: f"Non fonctionnel ({r.category.value})" for r in req.non_functional})
                    st.dataframe(
                        pd.DataFrame([{
                            "Besoin": c.requirement_id,
                            "Avis du LLM": llm_view.get(c.requirement_id, "-"),
                            "Classe ML": c.ml_label_name,
                            "Confiance": c.confidence,
                            "Statut": ml_status(c),
                        } for c in ml_items]),
                        column_config={"Confiance": st.column_config.ProgressColumn(
                            "Confiance", min_value=0.0, max_value=1.0, format="percent")},
                        use_container_width=True, hide_index=True,
                    )
                    st.caption(f"En dessous de {ML_MIN_CONFIDENCE:.0%} de confiance, le ML s'abstient : "
                               "il ne confirme ni ne contredit le LLM.")
                    for c in ml_items:
                        if c.alert:
                            st.warning(f"**{c.requirement_id}** : {c.alert}")
                else:
                    st.info("Classifieur ML indisponible : lancez `python -m src.ml.train` pour entraîner le modèle.")
            elif ml_items:
                to_check = [c for c in ml_items if c.alert]
                if to_check:
                    st.subheader("Points à vérifier")
                    for c in to_check:
                        kind = "un besoin fonctionnel" if c.ml_functional else f"une exigence de type « {c.ml_label_name} »"
                        st.warning(f"**{c.requirement_id}** pourrait plutôt être {kind} : à confirmer avec vous.")
        else:
            empty_state()

    # --- ONGLET 3 : ARCHITECTURE ---
    with tab3:
        if model:
            comparaison = model.comparisons[0] if model.comparisons else None
            best_total = comparaison.options[0].total if comparaison else None
            show_html(
                '<div class="winner"><div class="lbl">Style recommandé</div>',
                f'<h2 class="grad-text">{esc(pretty(model.style.name.value))}</h2>',
                f"<p>{esc(model.style.justification)}</p>",
                (f'<div class="score-ring"><b>{best_total}</b><span>/ 5 pondéré</span></div>' if best_total else ""),
                "</div>",
            )

            if comparaison:
                st.subheader("Comparaison des styles")
                rows = [{"Style": pretty(o.option), "Critère": s.criterion, "Note": s.score, "Justification": s.comment}
                        for o in comparaison.options for s in o.scores]
                df = pd.DataFrame(rows)
                c_left, c_right = st.columns([1.6, 1], gap="large")
                with c_left:
                    base = alt.Chart(df).encode(
                        x=alt.X("Style:N", title=None, sort=[pretty(o.option) for o in comparaison.options],
                                axis=alt.Axis(labelAngle=0, labelColor="#cbd5e1")),
                        y=alt.Y("Critère:N", title=None, axis=alt.Axis(labelColor="#cbd5e1")),
                    )
                    heat = base.mark_rect(cornerRadius=8, stroke="#070b18", strokeWidth=3).encode(
                        color=alt.Color("Note:Q", scale=alt.Scale(domain=[1, 5], range=["#1e1b4b", "#6366f1", "#22d3ee"]),
                                        legend=None),
                        tooltip=["Style", "Critère", "Note", "Justification"],
                    )
                    text = base.mark_text(fontSize=15, fontWeight="bold", color="white").encode(text="Note:Q")
                    st.altair_chart((heat + text).properties(height=290).configure_view(stroke=None)
                                    .configure(background="transparent"), use_container_width=True)
                with c_right:
                    totals = pd.DataFrame([{"Style": pretty(o.option), "Total": o.total,
                                            "Recommandé": o.option == comparaison.recommended}
                                           for o in comparaison.options])
                    bars = alt.Chart(totals).mark_bar(cornerRadiusEnd=8, height=26).encode(
                        x=alt.X("Total:Q", scale=alt.Scale(domain=[0, 5]), title="Total pondéré / 5",
                                axis=alt.Axis(labelColor="#94a3b8", titleColor="#94a3b8", gridColor="#1e293b")),
                        y=alt.Y("Style:N", sort="-x", title=None, axis=alt.Axis(labelColor="#cbd5e1")),
                        color=alt.condition("datum['Recommandé']", alt.value("#a78bfa"), alt.value("#334155")),
                        tooltip=["Style", "Total"],
                    )
                    labels = bars.mark_text(align="left", dx=6, color="white", fontWeight="bold").encode(text="Total:Q")
                    st.altair_chart((bars + labels).properties(height=290).configure_view(stroke=None)
                                    .configure(background="transparent"), use_container_width=True)
                with st.expander("Justification de la comparaison", expanded=False):
                    st.write(client_text(comparaison.rationale))

            st.subheader("Composants du système")
            show_html('<div class="grid">', *(
                f'<div class="card"><span class="rid">{esc(c.type.value)}</span>'
                f'<h4>{COMPONENT_ICONS.get(c.type.value, "•")} {esc(c.name)}</h4>'
                f"<p>{esc(c.responsibility)}</p><div style=\"margin-top:.5rem\">"
                + "".join(f'<span class="chip tech">{esc(t)}</span>' for t in c.technologies)
                + "".join(f'<span class="chip">{esc(s)}</span>' for s in c.satisfies)
                + "</div></div>"
                for c in model.components), "</div>")

            if model.decisions:
                st.subheader("Décisions architecturales")
                for d in model.decisions:
                    with st.expander(f"{d.id} · {d.title} → {d.choice}"):
                        st.write(d.justification)
                        if d.alternatives:
                            show_html("".join(f'<span class="chip">↔ {esc(a)}</span>' for a in d.alternatives))

            effort = st.session_state.effort
            if effort is not None:
                st.subheader("Effort de développement estimé")
                show_html(
                    '<div class="kpis" style="grid-template-columns:repeat(3,1fr)">',
                    f'<div class="kpi"><b class="grad-text">{effort.effort_hours_min:.0f} – {effort.effort_hours_max:.0f} h</b>'
                    "<span>fourchette en heures-personnes</span></div>",
                    f'<div class="kpi"><b>{effort.effort_hours_point:.0f} h</b>'
                    f"<span>valeur centrale (≈ {effort.person_days_point:.0f} jours-personnes)</span></div>",
                    f'<div class="kpi"><b>{effort.weeks_point:.1f} sem.</b>'
                    f"<span>pour une équipe de {effort.team_size} personne(s)</span></div>",
                    "</div>",
                )
                st.caption("Ordre de grandeur indicatif, calculé à partir de projets réels : "
                           "l'estimation d'effort reste imprécise, même pour des experts.")
                if DEV:
                    for warning in effort.warnings:
                        st.warning(warning)
                    fp = effort.function_points
                    with st.expander("Détail du calcul (points de fonction et modèle)"):
                        st.dataframe(pd.DataFrame([
                            {"Type": "EI – entrées (créer, publier, payer…)", "Nombre": fp["EI"], "Poids": 4},
                            {"Type": "EO – sorties (rapports, notifications…)", "Nombre": fp["EO"], "Poids": 5},
                            {"Type": "EQ – requêtes (consulter, rechercher…)", "Nombre": fp["EQ"], "Poids": 4},
                            {"Type": "ILF – données internes (entités, bases)", "Nombre": fp["ILF"], "Poids": 10},
                            {"Type": "EIF – interfaces externes (API, paiement…)", "Nombre": fp["EIF"], "Poids": 7},
                        ]), use_container_width=True, hide_index=True)
                        st.write(f"Total non ajusté : **{effort.ufp} points de fonction** · modèle "
                                 f"`{effort.model_name}` · confiance {effort.confidence:.0%}")

            st.subheader("Validation de cohérence")
            if model.validation:
                if model.validation.is_valid:
                    st.success("Modèle cohérent : aucune erreur bloquante.")
                else:
                    st.error("Le modèle contient des erreurs.")
                icons = {"error": "❌", "warning": "⚠️", "info": "ℹ️"}
                issues = [i for i in model.validation.issues if DEV or "modèle ML" not in i.message]
                show_html(*(f'<div class="issue {i.severity.value}">{icons.get(i.severity.value, "-")} {esc(i.message)}</div>'
                            for i in issues))
        else:
            empty_state()

    # --- ONGLET 4 : DIAGRAMMES ---
    with tab4:
        if model:
            d_tab1, d_tab2, d_tab3 = st.tabs(["C4 Container", "UML Component", "UML Sequence"])
            with d_tab1:
                st.caption("Vue C4 de niveau 2 : les conteneurs du système et leurs échanges.")
                afficher_diagramme_mermaid(model.diagrams.c4_container, "c4_container")
            with d_tab2:
                st.caption("Composants, modules internes et dépendances.")
                afficher_diagramme_mermaid(model.diagrams.component, "uml_component")
            with d_tab3:
                if model.diagrams.sequences:
                    titled = model.requirements.sequence_scenarios
                    for i, seq_code in enumerate(model.diagrams.sequences, 1):
                        label = titled[(i - 1) % len(titled)].title if titled else f"Scénario {i}"
                        st.markdown(f"#### {label}")
                        afficher_diagramme_mermaid(seq_code, f"sequence_{i}")
                else:
                    st.info("Aucun diagramme de séquence généré.")
        else:
            empty_state()

    # --- ONGLET 5 : RAPPORT ---
    with tab5:
        if model:
            report_text = report_with_diagrams(client_report(generate_markdown_report(model, st.session_state.effort)))
            c1, c2 = st.columns([3, 1])
            c1.subheader("Rapport d'architecture")
            with c2:
                st.download_button(
                    label="📥 Télécharger (.md)", data=report_text, type="primary", use_container_width=True,
                    file_name=f"rapport_{model.requirements.project_name.lower().replace(' ', '_')}.md",
                    mime="text/markdown",
                )
            with st.expander("Aperçu du rapport", expanded=True):
                st.markdown(report_text)
        else:
            empty_state()

    # --- ONGLET 6 : MODÈLE ML ---
    if tab6 is not None:
        with tab6:
            metrics = load_metrics()
            st.subheader("Classifieur d'exigences")
            if metrics:
                deployed = metrics["modele_deploye"]
                cv = deployed["validation_croisee_francais"]
                st.caption("TF-IDF (mots + caractères) + SVM linéaire, entraîné sur "
                           f"{deployed['donnees']['total_entrainement_final']} exigences (anglais Promise+ et français).")
                show_html(
                    '<div class="kpis" style="grid-template-columns:repeat(3,1fr)">',
                    f'<div class="kpi"><b class="grad-text">{cv["accuracy_fonctionnel_vs_nf"]:.0%}</b>'
                    "<span>fonctionnel / non fonctionnel (FR)</span></div>",
                    f'<div class="kpi"><b>{cv["accuracy_5_categories"]:.0%}</b><span>5 catégories projet (FR)</span></div>',
                    f'<div class="kpi"><b>{cv["accuracy"]:.0%}</b><span>12 classes (FR)</span></div>',
                    "</div>",
                )
                if "baseline_anglais" in metrics:
                    st.subheader("Comparaison des modèles")
                    st.caption("Promise+, anglais, validation croisée 10 folds.")
                    rows = [{"Modèle": name.replace("_", " "), "Mesure": label, "Valeur": r[key]}
                            for name, r in metrics["baseline_anglais"]["modeles"].items()
                            for key, label in (("accuracy", "Accuracy"), ("f1_pondere", "F1 pondéré"), ("f1_macro", "F1 macro"))]
                    chart = alt.Chart(pd.DataFrame(rows)).mark_bar(cornerRadiusEnd=6).encode(
                        y=alt.Y("Modèle:N", title=None, axis=alt.Axis(labelColor="#cbd5e1")),
                        yOffset="Mesure:N",
                        x=alt.X("Valeur:Q", scale=alt.Scale(domain=[0, 1]), title=None,
                                axis=alt.Axis(format="%", labelColor="#94a3b8", gridColor="#1e293b")),
                        color=alt.Color("Mesure:N", scale=alt.Scale(range=["#22d3ee", "#818cf8", "#f472b6"]),
                                        legend=alt.Legend(orient="bottom", labelColor="#cbd5e1", title=None)),
                        tooltip=["Modèle", "Mesure", alt.Tooltip("Valeur:Q", format=".1%")],
                    )
                    st.altair_chart(chart.properties(height=260).configure_view(stroke=None)
                                    .configure(background="transparent"), use_container_width=True)
                st.subheader("Matrices de confusion")
                m1, m2 = st.columns(2)
                for col, image, legend in ((m1, "baseline_en_confusion_matrix.png", "Anglais (CV 10 folds)"),
                                           (m2, "francais_confusion_matrix.png", "Français (test strict)")):
                    if (REPORTS_DIR / image).exists():
                        col.image(str(REPORTS_DIR / image), caption=legend)
            else:
                st.info("Aucune métrique : lancez `python -m src.ml.train`.")

            st.subheader("Estimateur d'effort (régression)")
            effort_metrics = (json.loads(EFFORT_METRICS_PATH.read_text(encoding="utf-8"))
                              if EFFORT_METRICS_PATH.exists() else None)
            if effort_metrics:
                det, size = effort_metrics["detailed_china"], effort_metrics["size_multisource"]
                st.caption(f"Effort réel en heures-personnes. Modèle principal : {det['model'].replace('_', ' ')} "
                           f"sur {det['trained_rows']} projets China (points de fonction détaillés), combiné à un "
                           f"modèle de taille entraîné sur {size['trained_rows']} projets (China, Desharnais, Maxwell, "
                           "Kitchenham). Validation croisée 5 folds.")
                show_html(
                    '<div class="kpis" style="grid-template-columns:repeat(3,1fr)">',
                    f'<div class="kpi"><b>{det["cv"]["median_abs_error_hours"]:.0f} h</b><span>erreur médiane (China)</span></div>',
                    f'<div class="kpi"><b>{det["cv"]["r2"]:.2f}</b><span>R² (China)</span></div>',
                    f'<div class="kpi"><b>{size["cv"]["r2"]:.2f}</b><span>R² (modèle de taille, 4 sources)</span></div>',
                    "</div>",
                )
                st.dataframe(pd.DataFrame([
                    {"Modèle": name.replace("_", " "), "MAE (h)": m["mae_hours"], "MAPE (%)": m["mape_percent"], "R²": m["r2"]}
                    for name, m in det["all_cv"].items()]), use_container_width=True, hide_index=True)
                st.caption("Validation externe (entraîné sans la source testée) : "
                           + " · ".join(f"{src} R² {m['r2']:.2f}" for src, m in size["external"].items()))
            else:
                st.info("Aucune métrique : lancez `python -m src.ml.train_effort`.")

            st.subheader("Tester une exigence")
            sample = st.text_input("Exigence :", placeholder="Ex : Le système doit répondre en moins de 2 secondes")
            if sample.strip():
                if ml_classifier.is_available():
                    p = ml_classifier.get_classifier().predict([sample.strip()])[0]
                    kind = "fonctionnelle" if p.functional else "non fonctionnelle"
                    verdict = "" if p.confidence >= ML_MIN_CONFIDENCE else " · ❔ confiance faible"
                    show_html(
                        '<div class="result"><span class="rid">PRÉDICTION</span>',
                        f'<h3 style="margin:.2rem 0">{esc(p.label_name)} <span class="chip cat">{kind}</span></h3>',
                        f'<p style="color:#94a3b8;margin:0 0 .6rem">Confiance {p.confidence:.0%}{verdict}</p>',
                        *(f'<div style="display:flex;justify-content:space-between;font-size:.88rem">'
                          f"<span>{esc(ml_classifier.LABEL_FR.get(c, c))}</span><span>{v:.0%}</span></div>"
                          f'<div class="bar"><i style="width:{v * 100:.0f}%"></i></div>' for c, v in p.top3),
                        "</div>",
                    )
                else:
                    st.warning("Modèle non entraîné : lancez `python -m src.ml.train`.")