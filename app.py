import streamlit as st

st.set_page_config(page_title="ArchMind AI", layout="wide")
st.title("🧠 ArchMind AI - Générateur d'Architecture")

# Création d'onglets pour simuler l'application finale
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "1. Description", 
    "2. Analyse des besoins", 
    "3. Architecture proposée", 
    "4. Diagrammes", 
    "5. Rapport"
])

with tab1:
    st.header("Décrivez votre projet")
    description = st.text_area("Langage naturel :", height=150, placeholder="Ex: Je souhaite une plateforme e-learning...")
    if st.button("Analyser le projet"):
        st.info("Fonctionnalité en cours de développement par le Membre 1 et 2.")

with tab2:
    st.header("Besoins extraits")
    st.write("Les besoins fonctionnels apparaîtront ici.")

with tab3:
    st.header("Comparaison des solutions")
    st.write("Le tableau de comparaison (Membre 3) apparaîtra ici.")

with tab4:
    st.header("Diagrammes Techniques (C4 / UML)")
    st.write("Les diagrammes générés s'afficheront ici.")

with tab5:
    st.header("Rapport Final")
    st.write("Bouton de téléchargement du rapport ici.")