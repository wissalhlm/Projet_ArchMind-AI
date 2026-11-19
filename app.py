import streamlit as st
from streamlit_mermaid import st_mermaid

st.title("Test Mermaid")
code_mermaid = """
graph TD;
    A[Client] --> B[Load Balancer];
    B --> C[Server];
"""
st_mermaid(code_mermaid)