import streamlit as st

from src.training_recommender import load_catalogue
from src.training_ui import training_cards

st.title("Model Training")
st.caption("Choose an AI model to find courses and tutorials on how to use it.")
catalogue = load_catalogue()
models = sorted({row["ai_tool"].strip() for row in catalogue if (row.get("ai_tool") or "").strip()}, key=str.casefold)
suggested = st.session_state.get("training_model")
index = models.index(suggested) if suggested in models else None
model = st.selectbox("AI model", models, index=index, key=f"training_model_selector_{suggested}", filter_mode=None)
if model is not None:
    training_cards(model)

