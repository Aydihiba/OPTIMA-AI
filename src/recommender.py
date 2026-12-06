from dataclasses import dataclass

import pandas as pd

from src.config import API, CARBON, DATE, ENERGY, IMPACTS, MODEL, PROVIDER, TIME, TOKENS, WATER, TaskRule
from src.preprocessing import AMBIGUOUS, ROW_LABEL


@dataclass
class Recommendation:
    date: pd.Timestamp | None
    observations: pd.DataFrame
    eligible: pd.DataFrame
    counts: dict[str, int]
    recommended: pd.Series | None = None
    baseline: pd.Series | None = None


def recommend(data: pd.DataFrame, rule: TaskRule, snapshot=None, accepts=None) -> Recommendation:
    observations = data.loc[data[TOKENS].eq(rule.tokens)]
    date = pd.Timestamp(snapshot) if snapshot is not None else observations[DATE].max()
    if pd.isna(date):
        return Recommendation(None, observations, observations, {})
    observations = observations.loc[observations[DATE].eq(date)]
    complete = observations[[rule.benchmark, TIME, *IMPACTS]].notna().all(axis=1)
    trusted = complete & ~observations[AMBIGUOUS]
    quality = observations[rule.benchmark].ge(rule.minimum)
    performance = observations[TIME].le(rule.seconds)
    meets_requirements = trusted & quality & performance
    if accepts is None:
        compatible = pd.Series(True, index=observations.index)
    else:
        compatible = pd.Series([accepts(row) for _, row in observations.iterrows()],
                               index=observations.index, dtype=bool)
    eligible = observations.loc[meets_requirements & compatible].sort_values(
        [CARBON, ENERGY, WATER, rule.benchmark, TIME, MODEL, PROVIDER, API, ROW_LABEL],
        ascending=[True, True, True, False, True, True, True, True, True], kind="stable",
    )
    counts = {
        "Comparable observations": len(observations),
        "Missing essential metrics": int((~complete).sum()),
        "Complete but ambiguous": int((complete & ~trusted).sum()),
        "Below minimum quality": int((trusted & ~quality).sum()),
        "Above response time limit": int((trusted & ~performance).sum()),
        "Outside verified compatibility": int((meets_requirements & ~compatible).sum()),
        "Eligible observations": len(eligible),
        "Eligible model names": eligible[MODEL].nunique(),
    }
    if eligible.empty:
        return Recommendation(date, observations, eligible, counts)
    # Stable sorting preserves the carbon-first order for tied quality scores.
    baseline = eligible.sort_values(rule.benchmark, ascending=False, kind="stable").iloc[0]
    return Recommendation(date, observations, eligible, counts, eligible.iloc[0], baseline)

