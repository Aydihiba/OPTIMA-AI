import csv
from io import BytesIO, StringIO
import re

import pandas as pd
from openpyxl import Workbook
from openpyxl.utils.exceptions import IllegalCharacterError


SIGNED_NUMBER = re.compile(r"[+-](?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
EXCEL_CELL_LENGTH = 32767


def read_table(content: bytes, suffix: str, sheet=0):
    buffer = BytesIO(content)
    if suffix == ".xlsx":
        return pd.read_excel(buffer, engine="openpyxl", sheet_name=sheet,
                             dtype=object, keep_default_na=False, na_values=[""])
    if suffix == ".csv":
        text = content.decode("utf-8-sig")
        records = csv.reader(StringIO(text), strict=True)
        headers = next(records, [])
        if not headers or any(not value.strip() for value in headers) or len(set(headers)) != len(headers):
            raise ValueError("CSV columns must have unique, nonempty headings.")
        if any(len(row) != len(headers) for row in records if row):
            raise ValueError("CSV rows must match the header width.")
        return pd.read_csv(StringIO(text), dtype=str, keep_default_na=False, na_values=[""])
    raise ValueError("Choose an Excel .xlsx file or a UTF-8 CSV.")


def sheet_names(content: bytes):
    with pd.ExcelFile(BytesIO(content), engine="openpyxl") as workbook:
        return workbook.sheet_names


def clean_table(table, remove_duplicates=False, sort_by=None, ascending=True):
    result = table.drop_duplicates() if remove_duplicates else table.copy()
    if sort_by is not None:
        result = result.sort_values(sort_by, ascending=ascending, kind="stable", na_position="last", key=sort_values)
    return result.reset_index(drop=True)


def sort_values(values):
    numeric = pd.to_numeric(values, errors="coerce")
    if numeric.notna().equals(values.notna()):
        return numeric
    return values.astype("string")


def summarize_numeric(table, column, group=None):
    valid = pd.to_numeric(table[column], errors="coerce").replace([float("inf"), float("-inf")], float("nan"))
    ignored = int((table[column].notna() & valid.isna()).sum())
    if group is None:
        groups = valid.to_frame("Value").assign(Group="All rows").groupby("Group")["Value"]
    else:
        groups = valid.groupby(table[group], dropna=False, sort=False)
    return groups.agg(Values="count", Total=lambda series: series.sum(min_count=1), Average="mean"), ignored


def export_table(table, suffix):
    if suffix == ".xlsx":
        if len(table) >= 1_048_576 or len(table.columns) > 16_384:
            raise ValueError("The export exceeds Excel's worksheet dimensions.")
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Cleaned data"
        append_excel_row(sheet, table.columns)
        for row in table.itertuples(index=False, name=None):
            append_excel_row(sheet, row)
        # Preserve text values that Excel might otherwise read as formulas or errors.
        for row in sheet.iter_rows():
            for cell in row:
                if cell.data_type in {"f", "e"}:
                    cell.data_type = "s"
        buffer = BytesIO()
        workbook.save(buffer)
        return buffer.getvalue()

    def csv_value(value):
        if isinstance(value, str):
            candidate = value.strip()
            if candidate.startswith(("=", "+", "-", "@")) and not SIGNED_NUMBER.fullmatch(candidate):
                return "'" + value
        return value

    exported = table.map(csv_value)
    exported.columns = [csv_value(column) for column in table.columns]
    return exported.to_csv(index=False).encode("utf-8-sig")


def append_excel_row(sheet, values):
    normalized = [None if pd.isna(value) else value for value in values]
    if any(isinstance(value, str) and len(value) > EXCEL_CELL_LENGTH for value in normalized):
        raise ValueError("A cell exceeds Excel's text length limit.")
    try:
        sheet.append(normalized)
    except IllegalCharacterError:
        raise ValueError("A cell contains a character that Excel cannot store.") from None

