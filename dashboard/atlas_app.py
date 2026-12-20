"""Run from the project root with streamlit run dashboard/app.py."""
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

HERE = Path(__file__).resolve().parent
st.set_page_config(page_title="Urban Scope · Bengaluru", layout="wide", initial_sidebar_state="collapsed")
st.markdown("""<style>
[data-testid="stHeader"],[data-testid="stToolbar"] {display:none}
.stMainBlockContainer,.block-container {padding:0!important;max-width:none!important}
iframe {height:100dvh!important;display:block}
</style>""", unsafe_allow_html=True)
viewer = components.declare_component("urban_scope", path=str(HERE/"viewer"))
viewer(key="urban_scope_explorer",default=None)
