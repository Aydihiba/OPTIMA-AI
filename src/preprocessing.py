from pathlib import Path

import numpy as np
import pandas as pd

from src.config import (
    API, BENCHMARKS, DATASET_NAMES, DATE, FIRST, IDENTITY, IMPACTS, LENGTH, LENGTHS,
    MODEL, PERCENT_BENCHMARKS, PROVIDER, REQUIRED, ROOT, SPEED, TIME, TOKENS,
)

AMBIGUOUS = "Ambiguous configuration"
ROW_LABEL = "Observation"


def dataset_path(root: Path = ROOT) -> Path:
    for name in DATASET_NAMES:
        path = root / name
        if path.is_file():
            return path
    raise FileNotFoundError("Place the official environmental CSV in the project directory.")


def validate_columns(columns):
    missing = sorted(set(REQUIRED) - set(columns))
    if missing:
        raise ValueError("Required CSV columns are missing: " + ", ".join(missing))


def number(series):
    return pd.to_numeric(series, errors="coerce").astype(float).replace([np.inf, -np.inf], np.nan)


def clean_observations(raw):
    validate_columns(raw.columns)
    data = raw.drop_duplicates().loc[:, list(REQUIRED)].copy()
    exact_duplicates = len(raw) - len(data)
    data[DATE] = pd.to_datetime(data[DATE], format="%m/%d/%Y", errors="coerce")
    for column in (*IDENTITY, LENGTH):
        data[column] = data[column].astype("string").str.strip().replace({"--": pd.NA, "": pd.NA})
    for column in (TOKENS, FIRST, SPEED, *IMPACTS, *BENCHMARKS):
        values = data[column].astype("string").str.strip()
        if column in PERCENT_BENCHMARKS:
            values = values.str.removesuffix("%")
        data[column] = number(values)
        data[column] = data[column].where(data[column].ge(0))
        if column in PERCENT_BENCHMARKS:
            data[column] = data[column].where(data[column].le(100))
    data[SPEED] = data[SPEED].where(data[SPEED].gt(0))
    usable = (
        data[[DATE, MODEL, API, PROVIDER]].notna().all(axis=1)
        & data[TOKENS].map(LENGTHS).eq(data[LENGTH]).fillna(False)
    )
    excluded = int((~usable).sum())
    data = data.loc[usable].reset_index(drop=True)
    data[TOKENS] = data[TOKENS].astype(int)
    data[TIME] = (data[FIRST] + data[TOKENS] / data[SPEED]).replace([np.inf, -np.inf], np.nan)
    data[AMBIGUOUS] = data.duplicated([DATE, TOKENS, *IDENTITY], keep=False)
    configurations = data[[MODEL, API, "Hardware", "Host", "ContextWindow"]].fillna("Unknown")
    data[ROW_LABEL] = configurations.agg(" · ".join, axis=1)
    variant_order = data.groupby([DATE, TOKENS, ROW_LABEL]).cumcount().add(1)
    repeats = data.duplicated([DATE, TOKENS, ROW_LABEL], keep=False)
    data.loc[repeats, ROW_LABEL] += " · record " + variant_order.loc[repeats].astype(str)
    summary = {
        "raw_rows": len(raw), "columns": len(raw.columns), "exact_duplicates": exact_duplicates,
        "excluded_identity_date_or_length": excluded, "retained_rows": len(data),
        "models": data[MODEL].nunique(), "providers": data[PROVIDER].nunique(),
        "dates": data[DATE].nunique(), "first": data[DATE].min(), "latest": data[DATE].max(),
        "repeated_model_date_length_rows": int(data.duplicated([DATE, TOKENS, MODEL], keep=False).sum()),
        "ambiguous_configuration_rows": int(data[AMBIGUOUS].sum()),
        "missing": data[[*BENCHMARKS, FIRST, SPEED, TIME, *IMPACTS]].isna().sum().to_dict(),
    }
    return data, summary


def load_dataset(path=None):
    # Read all source fields once so equality checks include fields the app does not use.
    # The returned and cached frame retains only app fields.
    path = dataset_path() if path is None else Path(path)
    validate_columns(pd.read_csv(path, nrows=0).columns)
    return clean_observations(pd.read_csv(path, dtype=str))

