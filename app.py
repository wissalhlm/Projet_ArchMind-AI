"""Interface Streamlit (Membre 3). Aucune logique métier ici : voir src/pipeline.py."""
import streamlit as st

from src.pipeline import run_pipeline

st.set_page_config(page_title="ArchMind AI", layout="wide")
st.title("ArchMind AI")

description = st.text_area("Décrivez votre projet", height=200)
if st.button("Analyser") and description.strip():
    try:
        model = run_pipeline(description)
        st.json(model.model_dump())
    except NotImplementedError:
        st.warning("Pipeline pas encore implémenté.")
