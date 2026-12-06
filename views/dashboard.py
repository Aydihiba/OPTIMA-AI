import pandas as pd
import plotly.express as px
import streamlit as st

from src.config import BENCHMARKS, CARBON, DATE, IMPACTS, LENGTHS, MODEL, PROVIDER, SPEED, TIME, TOKENS
from src.preprocessing import AMBIGUOUS, ROW_LABEL
from src.ui import chart, get_data, metric_labels, metric_row

st.title("Green Performance Dashboard")
st.caption("Explore model observations at one snapshot date and one generated output length.")
data, summary = get_data()
metric_row([
    ("Model names", summary["models"], ":material/memory:"),
    ("Providers", summary["providers"], ":material/domain:"),
    ("Snapshot dates", summary["dates"], ":material/calendar_month:"),
    ("Output lengths", data[TOKENS].nunique(), ":material/format_list_numbered:"),
])
left, middle, right = st.columns(3)
available_lengths = sorted(data[TOKENS].unique())
tokens = left.selectbox("Generated output length", available_lengths, index=available_lengths.index(1000) if 1000 in available_lengths else 0,
                        format_func=lambda value: f"{LENGTHS[value]} · {value:,} tokens", key="dashboard_tokens", filter_mode=None)
same_length = data.loc[data[TOKENS].eq(tokens)]
snapshot = middle.selectbox("Snapshot date", sorted(same_length[DATE].unique(), reverse=True),
                            format_func=lambda value: value.strftime("%b %d, %Y"), key="dashboard_date", filter_mode=None)
benchmark = right.selectbox("Quality benchmark", BENCHMARKS, index=1, key="dashboard_benchmark", filter_mode=None)
filtered = same_length.loc[same_length[DATE].eq(snapshot)]
left, right = st.columns(2)
providers = left.multiselect("Company", sorted(filtered[PROVIDER].unique()), key="dashboard_providers", filter_mode=None)
if providers:
    filtered = filtered.loc[filtered[PROVIDER].isin(providers)]
models = right.multiselect("Model", sorted(filtered[MODEL].unique()), key="dashboard_models", filter_mode=None)
if models:
    filtered = filtered.loc[filtered[MODEL].isin(models)]
if filtered.empty:
    st.info("No observations match the current filters.")
    st.stop()
st.caption(f"{len(filtered):,} observations · {int(filtered[AMBIGUOUS].sum())} ambiguous configurations retained for exploration")
with st.expander("Coverage and data quality"):
    st.write(f"{summary['raw_rows']:,} source observations, {summary['columns']} columns, "
             f"{summary['exact_duplicates']} exact duplicates, {summary['excluded_identity_date_or_length']} invalid identity/date/length rows.")
    st.write(f"{summary['ambiguous_configuration_rows']:,} rows with unresolved configuration conflicts across all snapshots.")
    fields = [*BENCHMARKS, *IMPACTS, SPEED, TIME]
    covered = filtered[fields].notna().sum()
    coverage = pd.DataFrame({
        "Metric": fields, "Available in selection": covered.values, "Selection coverage (%)": (100 * covered / len(filtered)).round(2).values,
        "Missing across dataset": [summary["missing"][field] for field in fields],
    })
    st.dataframe(coverage, hide_index=True, alt="Benchmark, environmental and performance coverage with missing observation counts.")

labels = metric_labels(benchmark)
bar_columns = [CARBON, *[column for column in IMPACTS if column != CARBON], TIME]
for row in range(0, len(bar_columns), 2):
    for slot, metric in zip(st.columns(2), bar_columns[row:row + 2]):
        with slot.container(border=True):
            st.markdown(f"**{labels[metric]} by model**")
            shown = filtered.dropna(subset=[metric]).nsmallest(15, metric).sort_values(metric, ascending=False)
            if shown.empty:
                st.caption("No reported values for this selection.")
                continue
            # Model variants remain separate bars even when they share a display name.
            short_labels = shown[MODEL].where(~shown[MODEL].duplicated(keep=False),
                                             shown[MODEL] + " · " + shown.groupby(MODEL).cumcount().add(1).astype(str))
            figure = px.bar(shown.assign(Display=short_labels), x=metric, y="Display", orientation="h",
                            color_discrete_sequence=["#047857"], labels={**labels, "Display": "Model"},
                            hover_data=[ROW_LABEL, PROVIDER])
            figure.update_yaxes(automargin=True)
            smallest = shown.iloc[-1]
            chart(figure, f"Lowest observation is {smallest[MODEL]} at {smallest[metric]:.4g}. "
                  f"Up to 15 lowest observed values for {labels[metric]}.", f"dash_bar_{metric}", height=410)

for slot, metric in zip(st.columns(2), [benchmark, SPEED]):
    with slot.container(border=True):
        st.markdown(f"**{labels[metric]} versus carbon**")
        points = filtered.dropna(subset=[metric, CARBON])
        if points.empty:
            st.caption("No observations report both metrics.")
            continue
        figure = px.scatter(points, x=metric, y=CARBON, color=PROVIDER, symbol=PROVIDER, hover_name=MODEL,
                            hover_data=[ROW_LABEL], labels=labels)
        chart(figure, f"{len(points)} observations pair {labels[metric]} with carbon. Model name and provider are in point details.",
              f"dash_scatter_{metric}")

st.subheader("Comparable observations")
fields = [MODEL, PROVIDER, ROW_LABEL, benchmark, *IMPACTS, SPEED, TIME, AMBIGUOUS]
st.dataframe(filtered[fields].rename(columns=labels), hide_index=True,
             alt="All filtered observations with benchmark, environmental values, speed and ambiguity status.")

