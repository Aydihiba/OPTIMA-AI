"""Run with python -m src.evaluation against the supplied CSV."""
from dataclasses import replace
from itertools import product

import pandas as pd

from src.config import DATE, IMPACTS, MODEL, TASKS, TIME
from src.impact_calculator import reduction
from src.preprocessing import load_dataset
from src.recommender import recommend


EVALUATED_TASKS = (
    "Write an administrative document", "Correct a professional document", "Summarize a document",
    "Write or debug code", "Analyze data",
)


def evaluate(data):
    snapshots = sorted(data[DATE].unique())
    checkpoints = [snapshots[len(snapshots) * fraction // 4] for fraction in range(1, 4)] + [snapshots[-1]]
    rows = []
    for task, snapshot, urgent in product(EVALUATED_TASKS, checkpoints, (False, True)):
        configured = TASKS[task]
        rule = replace(configured, seconds=configured.seconds // 2) if urgent else configured
        result = recommend(data, rule, snapshot)
        model, baseline = result.recommended, result.baseline
        row = {"Task": task, "Date": str(snapshot.date()), "Urgent": urgent, "Tokens": rule.tokens,
               "Eligible": len(result.eligible), "Feasible": model is not None}
        if model is not None:
            row.update({"Model": model[MODEL], "Baseline": baseline[MODEL],
                        "Quality met": bool(model[rule.benchmark] >= rule.minimum),
                        "Time met": bool(model[TIME] <= rule.seconds)})
            for metric, (name, _, _) in IMPACTS.items():
                row[f"{name} reduction (%)"] = reduction(baseline[metric], model[metric])
                row[f"{name} increased"] = bool(model[metric] > baseline[metric])
        else:
            row.update(result.counts)
        rows.append(row)
    return pd.DataFrame(rows)


def print_reference(data, task, explicit_baseline=None):
    rule = TASKS[task]
    result = recommend(data, rule, "2026-11-18")
    print(f"\n{task} | {result.date.date()} | {rule.tokens} generated tokens")
    if result.recommended is None:
        print("No feasible observations.", result.counts)
        return
    baseline = result.baseline
    if explicit_baseline:
        candidates = result.eligible.loc[result.eligible[MODEL].eq(explicit_baseline)]
        if len(candidates) != 1:
            print(f"Expected one eligible observation for {explicit_baseline}, found {len(candidates)}.")
            return
        baseline = candidates.iloc[0]
    model = result.recommended
    print(f"{rule.benchmark} >= {rule.minimum}; estimated time <= {rule.seconds} s; {len(result.eligible)} eligible")
    columns = [MODEL, rule.benchmark, TIME, *IMPACTS]
    print(pd.DataFrame([baseline[columns], model[columns]]).to_string(index=False))
    print("Reductions (%)", {name: round(float(reduction(baseline[metric], model[metric])), 4)
                          if baseline[metric] > 0 else None
                          for metric, (name, _, _) in IMPACTS.items()})
    if rule.proxy:
        print(rule.proxy)


def main():
    data, summary = load_dataset()
    rows = evaluate(data)
    feasible = rows.loc[rows["Feasible"]]
    print(f"{summary['raw_rows']:,} rows, {summary['columns']} columns, {summary['models']} model names, "
          f"{summary['providers']} providers, {summary['dates']} snapshots.")
    print("Benchmark-based evaluation. Real administrative output quality was not tested.")
    print(f"{len(rows)} total scenarios, {len(feasible)} feasible, {len(rows) - len(feasible)} infeasible.")
    if not feasible.empty:
        print(f"Among feasible scenarios: quality satisfaction {feasible['Quality met'].mean():.1%}, "
              f"time satisfaction {feasible['Time met'].mean():.1%}.")
        for name, _, _ in IMPACTS.values():
            values = feasible[f"{name} reduction (%)"].dropna()
            print(f"{name}: mean {values.mean():.2f}%, median {values.median():.2f}%, "
                  f"{values.gt(0).sum()}/{len(values)} improved ({values.gt(0).mean():.1%}).")
        changed = feasible.loc[feasible["Energy increased"].eq(True) | feasible["Water increased"].eq(True)]
        fields = ["Task", "Date", "Urgent", "Model", "Baseline", "Energy reduction (%)", "Water reduction (%)"]
        print("Secondary metric increases")
        print(changed[fields].to_string(index=False) if not changed.empty else "None in these scenarios.")
    print("\nInfeasible scenarios and screening counts")
    print(rows.loc[~rows["Feasible"]].dropna(axis=1, how="all").to_string(index=False))
    print("\nAll scenario outcomes")
    fields = ["Task", "Date", "Urgent", "Tokens", "Eligible", "Feasible"]
    print(rows[fields].to_string(index=False))
    print_reference(data, "Write or debug code", "GPT-5 (high)")
    print_reference(data, "Generate a professional report")


if __name__ == "__main__":
    main()

