"""Streamlit Community Cloud entry point; dashboard is also standalone HTML."""
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
st.set_page_config(page_title="Zippto Night Owl | Decision Room",layout="wide",initial_sidebar_state="collapsed")
st.markdown("<style>[data-testid='stHeader']{display:none} .block-container{padding:0;max-width:100%}</style>",unsafe_allow_html=True)
components.html((Path(__file__).parent/"dashboard.html").read_text(encoding="utf-8"),height=1900,scrolling=True)
