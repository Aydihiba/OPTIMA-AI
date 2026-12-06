import streamlit as st

from src.config import ROOT

st.set_page_config(page_title="EcoWork AI", page_icon=":material/eco:", layout="wide")
st.logo(str(ROOT / "assets" / "logo.svg"), size="large")
with st.sidebar:
    st.caption("Smart & sustainable administration")
    st.markdown("**MindShift 3.0**")

navigation = st.navigation([
    st.Page("views/home.py", title="Home", icon=":material/home:", default=True),
    st.Page("views/assistant.py", title="Smart AI Assistant", icon=":material/auto_awesome:"),
    st.Page("views/dashboard.py", title="Green Performance Dashboard", icon=":material/monitoring:"),
    st.Page("views/optimizer.py", title="File & Prompt Optimizer", icon=":material/tune:"),
    st.Page("views/training.py", title="Model Training", icon=":material/school:"),
])
navigation.run()

