import pandas as pd

from src.config import IMPACTS


def reduction(baseline, recommended):
    if pd.isna(baseline) or pd.isna(recommended) or baseline <= 0:
        return None
    return (baseline - recommended) / baseline * 100


def project(baseline, recommended, requests_per_day, employees, days):
    count = requests_per_day * employees * days
    rows = []
    for metric, (label, _, unit) in IMPACTS.items():
        before = baseline[metric] * count / 1000
        after = recommended[metric] * count / 1000
        rows.append({"Metric": label, "Unit": unit, "Baseline": before, "Recommended": after,
                     "Baseline minus recommended": before - after})
    return count, rows

