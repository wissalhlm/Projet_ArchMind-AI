import streamlit as st
import base64
import zlib
import urllib.parse

# --- IMPORTS DES MODULES DE L'ÉQUIPE ---
from src.services.requirements_analyzer import analyze_requirements
from src.engine.architecture.architecture_engine import build_architecture
from src.engine.evaluation.solution_comparator import compare_architectures
from src.generators.c4_generator import generate_c4_diagram
from src.generators.component_generator import generate_component
from src.generators.sequence_generator import generate_sequence_diagram
from src.generators.report_generator import generate_markdown_report

st.set_page_config(page_title="ArchMind AI", page_icon="🧠", layout="wide")

# ==========================================
# FONCTION D'AFFICHAGE ULTRA-ROBUSTE (KROKI.IO)
# ==========================================
def afficher_diagramme_mermaid(code_mermaid):
    """
    Encode le code Mermaid en base64 et utilise l'API Kroki.io 
    pour générer une image SVG parfaite, sans bug d'affichage.
    """
    try:
        # 1. Encodage du texte en base64 (méthode officielle Kroki)
        compressed = zlib.compress(code_mermaid.encode('utf-8'), 9)
        encoded = base64.urlsafe_b64encode(compressed).decode('ascii')
        
        # 2. Création de l'URL de l'image
        url = f"https://kroki.io/mermaid/svg/{encoded}"
        
        # 3. Affichage de l'image avec Streamlit
        st.image(url, use_container_width=True)
    except Exception as e:
        st.error(f"Erreur de génération du diagramme : {e}")
        st.code(code_mermaid, language="mermaid")

# --- INITIALISATION DE LA MÉMOIRE ---
if "started" not in st.session_state:
    st.session_state.started = False
if "model" not in st.session_state:
    st.session_state.model = None

# ==========================================
# 1. PAGE D'ACCUEIL
# ==========================================
if not st.session_state.started:
    st.markdown("""
        <style>
        .title { font-size: 4em; font-weight: bold; color: #4A90E2; text-align: center; margin-bottom: 0; }
        .subtitle { font-size: 1.3em; text-align: center; color: #555; margin-bottom: 2em; }
        .feature-box { padding: 20px; border-radius: 10px; background-color: #f8f9fa; border-left: 5px solid #4A90E2; margin-bottom: 10px; height: 100%; }
        .feature-box h3 { color: #333; margin-top: 0; }
        </style>
    """, unsafe_allow_html=True)
    
    st.markdown('<p class="title">🧠 ArchMind AI</p>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">Transformez votre idée en architecture logicielle structurée, visualisable et justifiée.</p>', unsafe_allow_html=True)
    
    st.write("")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown('<div class="feature-box"><h3>🤖 1. Analyse IA</h3><p>Extraction automatique des besoins fonctionnels et non-fonctionnels.</p></div>', unsafe_allow_html=True)
    with col2:
        st.markdown('<div class="feature-box"><h3>🏗️ 2. Architecture</h3><p>Proposition du meilleur style architectural et des composants adaptés.</p></div>', unsafe_allow_html=True)
    with col3:
        st.markdown('<div class="feature-box"><h3>📊 3. Visualisation</h3><p>Génération de diagrammes C4, de composants et de séquence.</p></div>', unsafe_allow_html=True)
    
    st.write("")
    st.write("")
    _, col_btn, _ = st.columns([1, 1, 1])
    with col_btn:
        if st.button("🚀 Commencer la conception", type="primary", use_container_width=True):
            st.session_state.started = True
            st.rerun()

# ==========================================
# 2. APPLICATION PRINCIPALE
# ==========================================
else:
    with st.sidebar:
        st.title("🧠 ArchMind AI")
        if st.button("🏠 Retour à l'accueil", use_container_width=True):
            st.session_state.started = False
            st.session_state.model = None 
            st.rerun()
        st.divider()
        st.info("💡 **Astuce :** Décrivez votre projet avec le plus de détails possible.")

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "1. Description", "2. Analyse des besoins", "3. Architecture proposée", 
        "4. Diagrammes", "5. Rapport"
    ])

    # --- ONGLET 1 ---
    with tab1:
        st.header("Décrivez votre projet")
        user_input = st.text_area("Langage naturel :", height=200, placeholder="Ex: Je souhaite développer une plateforme e-learning...")
        
        if st.button("🚀 Analyser et générer l'architecture", type="primary"):
            if user_input.strip():
                try:
                    with st.spinner("1/2 : Analyse des besoins par l'IA..."):
                        requirements = analyze_requirements(user_input)
                    with st.spinner("2/2 : Conception de l'architecture..."):
                        model = build_architecture(requirements)
                        st.session_state.model = model
                    st.success("✅ Architecture générée avec succès !")
                    st.balloons()
                except Exception as e:
                    st.error(f"Une erreur est survenue : {e}")
            else:
                st.warning("Veuillez entrer une description.")

    model = st.session_state.model

    # --- ONGLET 2 ---
    with tab2:
        st.header("Besoins extraits")
        if model:
            st.write(f"**Projet :** {model.requirements.project_name}")
            st.write(f"**Résumé :** {model.requirements.summary}")
            st.subheader("Besoins fonctionnels")
            for req in model.requirements.functional:
                st.write(f"- **[{req.id}]** {req.description} *(Priorité: {req.priority.value})*")
            if model.requirements.non_functional:
                st.subheader("Besoins non-fonctionnels")
                for req in model.requirements.non_functional:
                    st.write(f"- **[{req.id}]** {req.description} *(Catégorie: {req.category.value})*")
            if model.requirements.questions:
                st.warning("⚠️ **Informations manquantes :**")
                for q in model.requirements.questions:
                    st.write(f"- {q.question}")
        else:
            st.info("👈 Veuillez d'abord analyser un projet dans l'onglet 1.")

    # --- ONGLET 3 ---
    with tab3:
        st.header("Comparaison des solutions")
        if model:
            comparaison = compare_architectures(model)
            st.subheader(f"Sujet : {comparaison.subject}")
            recommended_name = comparaison.recommended.replace("_", " ").title()
            st.success(f"Recommandation : **{recommended_name}**")
            st.write(f"*Justification :* {comparaison.rationale}")
            data_table = []
            for i in range(len(comparaison.options[0].scores)):
                row = {"Critère": comparaison.options[0].scores[i].criterion}
                for option in comparaison.options:
                    score = option.scores[i].score
                    comment = option.scores[i].comment
                    option_name = option.option.replace("_", " ").title()
                    row[option_name] = f"{score}/5 ({comment})"
                data_table.append(row)
            st.table(data_table)
        else:
            st.info("👈 Veuillez d'abord analyser un projet dans l'onglet 1.")

    # --- ONGLET 4 : DIAGRAMMES ---
    with tab4:
        st.header("Diagrammes Techniques")
        if model:
            d_tab1, d_tab2, d_tab3 = st.tabs(["C4 Container", "UML Component", "UML Sequence"])
            
            with d_tab1:
                st.subheader("Diagramme C4 Container")
                c4_code = generate_c4_diagram(model)
                afficher_diagramme_mermaid(c4_code)
                
            with d_tab2:
                st.subheader("Diagramme UML de Composants")
                comp_code = generate_component(model)
                afficher_diagramme_mermaid(comp_code)
                
            with d_tab3:
                st.subheader("Diagramme UML de Séquence")
                st.write("Scénario : Connexion d'un utilisateur")
                seq_code = generate_sequence_diagram(model)
                afficher_diagramme_mermaid(seq_code)
        else:
            st.info("👈 Veuillez d'abord analyser un projet dans l'onglet 1.")

    # --- ONGLET 5 ---
    with tab5:
        st.header("Rapport Final")
        if model:
            report_text = generate_markdown_report(model)
            with st.expander("Afficher / Masquer l'aperçu", expanded=True):
                st.markdown(report_text)
            st.divider()
            st.download_button(
                label="📥 Télécharger le rapport (Markdown)",
                data=report_text,
                file_name=f"rapport_{model.requirements.project_name.lower().replace(' ', '_')}.md",
                mime="text/markdown",
                type="primary"
            )
        else:
            st.info("👈 Veuillez d'abord analyser un projet dans l'onglet 1.")