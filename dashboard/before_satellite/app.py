"""Streamlit entry point for Urban Scope. Run atlas.py to refresh the offline snapshot."""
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
snapshot = HERE / "UrbanScope.html"
if not snapshot.exists():
    st.error("Map snapshot missing. Run python dashboard/atlas.py from the project folder.")
    st.stop()
if hasattr(st, 'iframe'):
    st.iframe(snapshot, height=800, alt='Urban Scope map explorer')
else:
    components.html(snapshot.read_text(encoding='utf-8'), height=800, scrolling=True)
