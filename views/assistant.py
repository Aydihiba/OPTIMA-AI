import pandas as pd
import streamlit as st

from src.capabilities import matches_model, verified_interfaces
from src.config import API, INDEX, IMPACTS, MODEL, OUTPUTS, PROVIDER, SPEED, TASK_CONTENTS, TIME
from src.impact_calculator import reduction
from src.preprocessing import ROW_LABEL
from src.recommender import recommend
from src.task_analyzer import FILE_WARNING, Request, analyze
from src.training_ui import training_cards
from src.ui import get_data, metric_labels, metric_row, paired_chart, score_text, score_unit, task_content_fields

FORM_FIELDS = ("task", "content", "description", "output", "urgency", "sensitive")


def clear_recommendation():
    st.session_state.pop("assistant_request", None)
    st.session_state.pop("training_model", None)


def submit_request():
    values = {field: st.session_state.get(f"assistant_{field}") for field in FORM_FIELDS}
    if any(value is None for value in values.values()):
        return
    if values["content"] not in TASK_CONTENTS.get(values["task"], ()):
        clear_recommendation()
        return
    st.session_state.pop("training_model", None)
    st.session_state.assistant_plan = analyze(Request(**values))
    if values["sensitive"]:
        values["description"] = ""
        st.session_state["assistant_description"] = ""
    st.session_state.assistant_request = Request(**values)


st.title("Smart AI Assistant")
st.caption("Find a model for your task and compare the evidence behind it.")
task_content_fields("assistant_task", "assistant_content", "What type of content will you use?", clear_recommendation)
with st.form("task_form"):
    st.text_area("Describe your request", key="assistant_description", max_chars=3000,
                 placeholder="I need to identify duplicate records, calculate totals and prepare a professional report.",
                 help="Describe the job in general terms. Leave out names, identifiers and confidential details.")
    left, right = st.columns(2)
    left.selectbox("What output would you like?", OUTPUTS, key="assistant_output", filter_mode=None)
    right.selectbox("Urgency", ("Normal", "Urgent"), key="assistant_urgency", filter_mode=None)
    st.checkbox("My content contains sensitive or personal information.", key="assistant_sensitive")
    st.form_submit_button("Find My Best Solution", type="primary", icon=":material/arrow_forward:",
                          on_click=submit_request)

request = st.session_state.get("assistant_request")
if request is None:
    st.stop()
plan = st.session_state.assistant_plan
rule = plan.rule
interfaces = verified_interfaces(request.content) if not request.sensitive else []
needs_visual_input = plan.route == "visual"
st.subheader("Your recommended solution")
st.caption(f"{request.task} · {request.content} → {request.output}")
if request.sensitive or (needs_visual_input and not interfaces):
    if request.sensitive:
        st.info("Use an approved internal workflow for sensitive information.")
    else:
        st.info("A verified image-input interface is required.")
    for warning in plan.warnings:
        st.warning(warning)
    if plan.route == "local":
        st.page_link("views/optimizer.py", label="Open the spreadsheet optimizer", icon=":material/tune:")
    st.stop()

data, summary = get_data()
result = recommend(data, rule, accepts=(lambda row: bool(matches_model(interfaces, row))) if needs_visual_input else None)
model = result.recommended
if result.date is None:
    st.warning(f"No comparable observations are available for {rule.tokens:,} generated tokens.")
else:
    st.caption(f"Snapshot {result.date:%b %d, %Y} · {rule.tokens:,} generated output tokens")
    if result.date != summary["latest"]:
        st.info("This is the most recent snapshot with observations for the selected output length.")
if rule.proxy:
    st.caption(rule.proxy)

with st.expander("Methodology and data availability"):
    st.write(f"Minimum {rule.benchmark} of {score_text(rule.minimum, rule.benchmark)}. "
             f"Maximum estimated response time of {rule.seconds} s. "
             "These are prototype design assumptions. Urgent requests halve the time limit.")
    st.write("Estimated response time = first answer token latency + generated output tokens ÷ median tokens per second.")
    st.caption("The formula estimates model response time. Your full workflow may take longer.")
    st.write("Eligible observations are ordered by carbon, then energy, water, higher quality and shorter response time.")
    st.caption("Counts for quality and latency can overlap. Missing metrics and ambiguous configurations are excluded first.")
    for label, value in result.counts.items():
        st.text(f"{label}  {value}")

if model is None:
    st.warning("No model meets the documented requirements with the available comparable evidence.")
    if result.counts:
        counts = result.counts
        st.write(f"{counts['Missing essential metrics']} missing essential metrics, "
                 f"{counts['Complete but ambiguous']} ambiguous, "
                 f"{counts['Below minimum quality']} below minimum quality, "
                 f"{counts['Above response time limit']} above the time limit, "
                 f"{counts['Outside verified compatibility']} otherwise eligible without verified input support. "
                 "Quality and latency counts may overlap.")
    st.write("For an urgent task that can wait, try Normal urgency. You can also prepare the source locally and follow an approved manual workflow.")
else:
    with st.container(border=True):
        st.markdown(f"### {model[MODEL]}")
        st.caption(f"{model[PROVIDER]} · API ID {model[API]}")
        if plan.route == "local":
            st.caption("Optional AI assistance for this spreadsheet task.")
        st.write(f"Lowest estimated carbon among {result.counts['Eligible model names']} eligible model names "
                 f"across {len(result.eligible)} eligible observations.")
        for interface in matches_model(interfaces, model):
            st.link_button(f"Verified input support on {interface['platform']}", interface["official_source_url"])
    st.session_state["training_model"] = model[MODEL]
    st.subheader("How to use this model")
    training_cards(model[MODEL])
    st.page_link("views/training.py", label="Browse training by model", icon=":material/school:")
    st.subheader("Model performance")
    metric_row([
        ("Task benchmark", score_text(model[rule.benchmark], rule.benchmark), ":material/fact_check:"),
        ("Estimated response time", f"{model[TIME]:.2f} s", ":material/timer:"),
        ("Generation throughput", f"{model[SPEED]:.2f} tokens/s", ":material/speed:"),
    ])
    st.caption(f"{rule.benchmark} minimum {score_text(rule.minimum, rule.benchmark)} · Time limit {rule.seconds} s")
    st.subheader("Estimated environmental impact per request")
    metric_row([(name, f"{model[metric]:.4g} {unit}", icon)
                for (metric, (name, unit, _)), icon in zip(
                    IMPACTS.items(), [":material/bolt:", ":material/co2:", ":material/water_drop:"])])

for warning in plan.warnings:
    st.warning(warning)
if plan.route == "local":
    st.page_link("views/optimizer.py", label="Open the spreadsheet optimizer", icon=":material/tune:")
    if model is not None and not matches_model(interfaces, model):
        st.warning(FILE_WARNING)
if model is None:
    st.stop()

st.subheader("Baseline comparison")
st.caption("The default baseline is the highest benchmark score among eligible observations. Ties follow the recommendation order.")
default_baseline = "Highest eligible quality"
same_slice = result.observations.set_index(ROW_LABEL, drop=False)
selected = st.selectbox("Comparison baseline", [default_baseline, *sorted(same_slice.index)],
                        key="comparison_baseline", filter_mode=None)
baseline = result.baseline if selected == default_baseline else same_slice.loc[selected]
if baseline[ROW_LABEL] not in set(result.eligible[ROW_LABEL]):
    st.warning("This baseline fails at least one eligibility check. Treat the comparison as descriptive.")
st.write(f"Baseline **{baseline[MODEL]}** · Recommended **{model[MODEL]}**")

metrics = [(rule.benchmark, "Benchmark quality", score_unit(rule.benchmark)),
           (TIME, "Estimated response time", "s")]
metrics += [(column, label, unit) for column, (label, unit, _) in IMPACTS.items()]
comparison_columns = st.columns(2)
for index, (column, label, unit) in enumerate(metrics):
    with comparison_columns[index % 2].container(border=True):
        st.markdown(f"**{label}**")
        before, after = baseline[column], model[column]
        if pd.isna(before):
            st.caption(f"Baseline unavailable · Recommended {after:.4g} {unit}")
            continue
        if column == rule.benchmark:
            delta_unit = "points" if column == INDEX else "percentage points"
            st.caption(f"Baseline {before:g} · Recommended {after:g} · Change {after - before:+g} {delta_unit}")
        else:
            change = reduction(before, after)
            trend = ("Percentage unavailable for a zero baseline" if change is None else
                     f"{abs(change):.2f}% {'lower' if change >= 0 else 'higher'}")
            st.caption(f"{before:.5g} → {after:.5g} {unit} · {trend}")
        paired_chart([before, after], ["Baseline", "Recommended"], [baseline[MODEL], model[MODEL]],
                     unit, label, f"comparison_{index}")

st.subheader("Why this recommendation?")
st.write(f"{model[MODEL]} scored {score_text(model[rule.benchmark], rule.benchmark)} "
         f"and its estimated response time was {model[TIME]:.2f} s. "
         f"It met both limits and had the lowest estimated carbon in the eligible set for this date and output length.")
st.caption("Benchmark evidence supports screening. Review the output on your own task before relying on it.")

st.subheader("Other suitable models")
columns = [MODEL, PROVIDER, API, rule.benchmark, TIME, SPEED, *IMPACTS, "Hardware", "Host", "ContextWindow"]
alternative = result.eligible.iloc[1:][columns].rename(columns=metric_labels(rule.benchmark))
if alternative.empty:
    st.caption("One observation met the constraints.")
else:
    st.dataframe(alternative, hide_index=True, alt="Other eligible configurations in the same snapshot and output category.")

