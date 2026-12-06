import plotly.express as px
import streamlit as st

from src.config import INDEX, IMPACTS, SPEED, TASK_CONTENTS, TASKS, TIME
from src.preprocessing import dataset_path, load_dataset
from src.prompt_generator import generate


@st.cache_data(max_entries=2, show_spinner=False)
def public_data(path, modified, size):
    return load_dataset(path)


def get_data():
    try:
        path = dataset_path()
        status = path.stat()
        with st.spinner("Loading the environmental dataset…"):
            data, summary = public_data(str(path), status.st_mtime_ns, status.st_size)
        if data.empty:
            raise ValueError("The environmental dataset has no usable observations.")
        return data, summary
    except (OSError, ValueError, UnicodeError) as error:
        st.error(f"Dataset unavailable. {error}")
        st.stop()


def task_content_fields(task_key, content_key, content_label, on_change):
    left, right = st.columns(2)
    task = left.selectbox("What task would you like to accomplish?", list(TASKS), key=task_key,
                          filter_mode=None, on_change=on_change)
    options = TASK_CONTENTS[task]
    previous_content = st.session_state.get(content_key)
    if previous_content is not None and previous_content not in options:
        st.session_state[content_key] = options[0]
    content = right.selectbox(content_label, options, key=content_key, filter_mode=None, on_change=on_change)
    return task, content


def score_unit(benchmark):
    return "points" if benchmark == INDEX else "%"


def score_text(value, benchmark):
    unit = score_unit(benchmark)
    return f"{value:g}%" if unit == "%" else f"{value:g} points"


def chart(figure, alt, key, height=335):
    figure.update_layout(height=height, margin=dict(l=10, r=12, t=20, b=16), showlegend=False)
    st.plotly_chart(figure, key=key, alt=alt, config={"displayModeBar": False})


def paired_chart(values, labels, models, unit, title, key):
    figure = px.bar(x=labels, y=values, color=labels, text_auto=".4g",
                    hover_name=models, color_discrete_sequence=["#475569", "#047857"],
                    labels={"x": "", "y": unit, "color": "Selection"})
    figure.update_yaxes(rangemode="tozero")
    chart(figure, f"{title}. Baseline {values[0]:.4g} {unit}, recommended {values[1]:.4g} {unit}.", key)


def metric_row(entries):
    for column, (label, value, icon) in zip(st.columns(len(entries)), entries):
        column.metric(label, value, icon=icon, border=True)


def prompt_box(request, plan, key):
    prompt = generate(request, plan)
    st.code(prompt, language=None, wrap_lines=True)
    st.download_button("Download optimized prompt", prompt, "ecowork-prompt.txt",
                       "text/plain", key=key, icon=":material/download:")


def metric_labels(benchmark):
    labels = {metric: f"{name} ({unit})" for metric, (name, unit, _) in IMPACTS.items()}
    return {**labels, benchmark: f"{benchmark} ({score_unit(benchmark)})",
            TIME: "Estimated response time (s)", SPEED: "Generation speed (tokens/s)"}

