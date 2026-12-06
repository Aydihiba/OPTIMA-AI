import streamlit as st

from src.config import ROOT
from src.ui import get_data, metric_row

st.html(ROOT / "assets" / "style.css")
st.html("""
<header class="eco-hero">
  <p>MindShift 3.0 · Smart &amp; Sustainable Administration</p>
  <h1>Work Smarter. Prompt Less.<br><span class="eco-accent">Impact Less.</span></h1>
  <p>Your intelligent assistant for smarter, faster and more sustainable professional workflows.</p>
</header>
""")
if st.button("Find My Best Solution", type="primary", icon=":material/arrow_forward:"):
    st.switch_page("views/assistant.py")

st.subheader("Tools for everyday administration")
features = [
    ("auto_awesome", "Smart AI Recommendation", "Find a model that meets the task’s quality and response-time requirements."),
    ("tune", "Task & File Optimization", "Check and clean spreadsheets, then prepare a reusable prompt."),
    ("monitoring", "Green Performance Analysis", "Compare estimated energy, carbon and water per request."),
    ("school", "Model Training", "Find courses and tutorials for the recommended model."),
]
for column, (icon, title, detail) in zip(st.columns(4), features):
    with column.container(border=True, height="stretch"):
        st.markdown(f"**:material/{icon}: {title}**")
        st.caption(detail)

st.subheader("How it works")
for column, (title, detail) in zip(st.columns(3), [
    ("Choose your task", "Describe what you need and the result you want."),
    ("Get your recommendation", "See an eligible model or a spreadsheet workflow."),
    ("Optimize your workflow", "Prepare the right input and compare estimated impact."),
]):
    column.markdown(f"**{title}**")
    column.caption(detail)

st.subheader("The data behind each recommendation")
_, summary = get_data()
metric_row([
    ("Observations", f"{summary['raw_rows']:,}", ":material/database:"),
    ("Model names", summary["models"], ":material/memory:"),
    ("Providers", summary["providers"], ":material/domain:"),
    ("Snapshot dates", summary["dates"], ":material/calendar_month:"),
])
st.caption(f"{summary['first'].date():%b %d, %Y} to {summary['latest'].date():%b %d, %Y}")
st.subheader("Empowering Employees. Serving Citizens. Protecting the Planet.")
for column, (title, detail) in zip(st.columns(3), [
    ("Social impact", "Make AI choices easier for staff who serve citizens."),
    ("Environmental impact", "Consider estimated resource use when selecting a model."),
    ("Professional productivity", "Reduce repetitive preparation with spreadsheet tools and reusable prompts."),
]):
    column.markdown(f"**{title}**")
    column.caption(detail)

