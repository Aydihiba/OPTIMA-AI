from pathlib import Path

import streamlit as st

from src.config import CONTENTS, OUTPUTS, ROOT
from src.file_optimizer import clean_table, export_table, read_table, sheet_names, summarize_numeric
from src.task_analyzer import PREPARATION, Request, analyze
from src.ui import metric_row, prompt_box, task_content_fields


def reset_export_options():
    for key in ("optimizer_sort", "optimizer_asc", "optimizer_dedup"):
        st.session_state.pop(key, None)


def clear_prompt():
    st.session_state.pop("optimizer_prompt", None)


def spreadsheet_tool():
    st.subheader("Inspect and clean a spreadsheet")
    st.info("Use fictional or appropriately authorized data. Files are processed in memory by the Streamlit server. "
            "Run locally on your computer for local processing. A hosted deployment receives uploads on its server.")
    source = st.segmented_control("Spreadsheet source", ["Upload a file", "Synthetic sample"],
                                  default="Upload a file", key="optimizer_source",
                                  on_change=reset_export_options)
    if source == "Synthetic sample":
        sample = ROOT / "assets" / "synthetic-expenses.xlsx"
        payload, suffix = sample.read_bytes(), sample.suffix
        st.download_button("Download fictional sample workbook", payload, sample.name,
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           key="sample_download")
    elif source == "Upload a file":
        uploaded = st.file_uploader("Excel workbook or UTF-8 CSV", type=["xlsx", "csv"],
                                    max_upload_size=20, key="optimizer_file", on_change=reset_export_options)
        if uploaded is None:
            return
        payload = uploaded.getvalue()
        suffix = Path(uploaded.name).suffix.lower()
    else:
        return
    try:
        sheet = 0
        if suffix == ".xlsx":
            st.warning("The Excel export creates a new single-sheet workbook. Complex formatting, formulas, "
                       "macros and other worksheet features may be lost.")
            sheet = st.selectbox("Worksheet", sheet_names(payload), key="optimizer_sheet",
                                 on_change=reset_export_options, filter_mode=None)
        table = read_table(payload, suffix, sheet)
    except Exception:
        # Parser exceptions can contain file content. Show fixed guidance.
        st.error("The file could not be read. Use a standard .xlsx workbook or a nonempty UTF-8 CSV.")
        return

    missing = table.isna().sum().rename("Missing values")
    metric_row([
        ("Rows", len(table), ":material/table_rows:"),
        ("Exact duplicate rows after first occurrence", int(table.duplicated().sum()), ":material/content_copy:"),
        ("Missing cells", int(missing.sum()), ":material/rule:"),
    ])
    st.dataframe(table.head(100), hide_index=True, alt="Uploaded data preview, up to the first 100 rows.")
    st.write("**Missing values by column**")
    st.dataframe(missing.rename_axis("Column").reset_index(), hide_index=True, alt="Number of missing cells in each source column.")
    left, right = st.columns(2)
    sort_by = left.selectbox("Sort by", [None, *table.columns], format_func=lambda value: "Keep source order" if value is None else str(value),
                             key="optimizer_sort", filter_mode=None)
    ascending = right.checkbox("Sort ascending", value=True, key="optimizer_asc")
    remove = st.checkbox("Remove exact duplicate rows from the export copy", key="optimizer_dedup")
    output = st.selectbox("Export format", ["CSV", "Excel"], key="optimizer_format", filter_mode=None)
    try:
        cleaned = clean_table(table, remove, sort_by, ascending)
        st.write(f"Export preview · {len(cleaned):,} rows · {len(table) - len(cleaned):,} exact duplicates removed")
        st.dataframe(cleaned.head(100), hide_index=True,
                     alt="Preview of the export copy after the selected sorting and duplicate options.")
        extension = ".xlsx" if output == "Excel" else ".csv"
        st.download_button("Download cleaned copy", export_table(cleaned, extension), f"ecowork-cleaned{extension}",
                           mime=("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" if output == "Excel" else "text/csv"),
                           key="optimizer_export", icon=":material/download:")
    except (TypeError, ValueError, OverflowError):
        st.error("The selected column contains mixed value types or the chosen format cannot represent the data. "
                 "Try keeping the source order or exporting CSV.")
        return
    with st.expander("Calculate totals and averages", on_change="rerun") as calculation:
        if calculation.open:
            left, right = st.columns(2)
            value = left.selectbox("Numeric column", list(cleaned.columns), index=None, key="summary_value", filter_mode=None)
            group = right.selectbox("Group by", [None, *cleaned.columns], key="summary_group",
                                    format_func=lambda item: "All rows" if item is None else str(item), filter_mode=None)
            if value is not None:
                summary, ignored = summarize_numeric(cleaned, value, group)
                st.caption(f"Calculated from the export preview. {ignored:,} nonnumeric values skipped.")
                st.dataframe(summary.rename_axis("Group").reset_index(), hide_index=True,
                             alt="Local totals, counts and averages for the chosen column and grouping.")


st.title("File & Prompt Optimizer")
st.caption("Prepare a source file or turn a task description into a structured prompt.")
tool = st.segmented_control("Tool", ["Spreadsheet tools", "Prompt builder", "File preparation"],
                            default="Spreadsheet tools", key="optimizer_tool")
if tool == "Spreadsheet tools":
    spreadsheet_tool()
elif tool == "File preparation":
    content = st.selectbox("Source content", CONTENTS, key="preparation_content", filter_mode=None)
    st.info(PREPARATION[content])
    st.caption("These are preparation instructions. The spreadsheet tool processes Excel and CSV files.")
elif tool == "Prompt builder":
    task, content = task_content_fields("prompt_task", "prompt_content", "Source content", clear_prompt)
    with st.form("standalone_prompt"):
        output = st.selectbox("Expected output", OUTPUTS, filter_mode=None)
        description = st.text_area("Request", max_chars=3000, help="Leave out personal details and confidential data.")
        sensitive = st.checkbox("My content contains sensitive or personal information.")
        submit = st.form_submit_button("Generate optimized prompt", type="primary")
    if submit:
        request = Request(task, content, description, output, sensitive=sensitive)
        st.session_state.optimizer_prompt = (Request(task, content, "" if sensitive else description, output,
                                                      sensitive=sensitive), analyze(request))
    if "optimizer_prompt" in st.session_state:
        saved, plan = st.session_state.optimizer_prompt
        st.info(PREPARATION[saved.content])
        prompt_box(saved, plan, "standalone_prompt_download")

