"""
Generate precomputed aggregate JSON for the backend.

Usage:
    python scripts/precompute.py
"""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "frontend/public/data"
OUTPUT = ROOT / "backend/data/aggregate.json"
YEARS = range(2026, 2036)
DECILES = [str(i) for i in range(1, 11)]
BUDGET = (
    "baseline_net_income",
    "budgetary_impact",
    "tax_revenue_impact",
    "benefit_spending_impact",
    "households",
)
POVERTY = {
    "poverty": {"all": "poverty", "child": "child_poverty"},
    "deep_poverty": {"all": "deep_poverty", "child": "deep_child_poverty"},
}
METRICS = {
    *BUDGET,
    "total_cost",
    "beneficiaries",
    "avg_benefit",
    "winners",
    "losers",
    "winners_rate",
    "losers_rate",
}
for groups in POVERTY.values():
    for prefix in groups.values():
        for suffix in ("baseline_rate", "reform_rate", "rate_change", "percent_change"):
            METRICS.add(f"{prefix}_{suffix}")

OUTCOMES = {
    "gain_more_than_5pct": "gain_more_5pct",
    "gain_less_than_5pct": "gain_less_5pct",
    "no_change": "no_change",
    "lose_less_than_5pct": "lose_less_5pct",
    "lose_more_than_5pct": "lose_more_5pct",
}


def read_table(filename, key, required):
    table = {year: {} for year in YEARS}
    with (DATA / filename).open(newline="") as source:
        for row in csv.DictReader(source):
            year = int(row.pop("year"))
            if year not in table:
                continue
            label = row.pop(key)
            if not label or label in table[year]:
                raise ValueError(f"{filename}: invalid {key} {label!r} for {year}")
            table[year][label] = {k: float(v) for k, v in row.items()}
    for year, rows in table.items():
        if rows.keys() != required:
            raise ValueError(
                f"{filename}: incomplete or unexpected {key} data for {year}"
            )
    return table


def annual_result(metrics, distribution, winners, brackets):
    values = {name: row["value"] for name, row in metrics.items()}
    budget = {name: values.pop(name) for name in BUDGET}
    return {
        **values,
        "budget": budget,
        "decile": {
            kind: {d: distribution[d][f"{kind}_change"] for d in DECILES}
            for kind in ("average", "relative")
        },
        "intra_decile": {
            "all": {name: winners["All"][col] for name, col in OUTCOMES.items()},
            "deciles": {
                name: [winners[d][col] for d in DECILES]
                for name, col in OUTCOMES.items()
            },
        },
        "poverty": {
            level: {
                group: {
                    scenario: values[f"{prefix}_{scenario}_rate"]
                    for scenario in ("baseline", "reform")
                }
                for group, prefix in groups.items()
            }
            for level, groups in POVERTY.items()
        },
        "by_income_bracket": [
            {
                "bracket": label,
                "beneficiaries": row["beneficiaries"],
                "total_cost": row["total_cost"],
                "avg_benefit": row["avg_benefit"],
            }
            for label, row in brackets.items()
        ],
    }


def main():
    metrics = read_table("metrics.csv", "metric", METRICS)
    dist = read_table("distributional_impact.csv", "decile", set(DECILES))
    winners = read_table("winners_losers.csv", "decile", {"All", *DECILES})
    brackets = read_table(
        "income_brackets.csv",
        "bracket",
        {
            "Under $50k",
            "$50k-$100k",
            "$100k-$200k",
            "$200k-$500k",
            "$500k-$1M",
            "$1M-$2M",
            "Over $2M",
        },
    )
    results = {
        year: annual_result(metrics[year], dist[year], winners[year], brackets[year])
        for year in YEARS
    }
    payload = json.dumps(results, allow_nan=False)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(payload)


if __name__ == "__main__":
    main()
