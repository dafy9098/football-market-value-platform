"""Precompute the aggregates the dashboard shows, so the API only serves a small JSON file.

Writes data/gold/insights.json with:
  age_curve   per position (and "All"): by age, how many valuations there are, the 25th, 50th
              and 75th percentile of market value, and how often the next valuation went
              up or down. Read from features_v2.parquet, so it needs build_features_v2.py.
  model       walk-forward results per test year plus the final 2025-2026 test, and the
              Rising rule comparison. Read from the CSV files that evaluate_models.py wrote
              under docs/model-comparison and docs/model-comparison-mae (optional).
Nothing here is a model output; it is counting and the saved evaluation results.
"""

import argparse
import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

POSITIONS = ("Attack", "Midfield", "Defender", "Goalkeeper")
MIN_AGE, MAX_AGE, MIN_ROWS = 16, 38, 30
CHOSEN_MODEL = "hgb_mae+extra"
RISING_RULES = ("model", "momentum", "age_only", "everyone_eligible")


def _round(value: float, digits: int = 4) -> float | None:
    return None if value is None or not np.isfinite(value) else round(float(value), digits)


def age_curve(gold_dir: Path) -> dict[str, list[dict]]:
    path = gold_dir / "features_v2.parquet"
    if not path.is_file():
        raise FileNotFoundError(f"{path} not found; run build_features_v2.py first")
    with duckdb.connect(":memory:") as con:
        frame = con.execute(
            """
            SELECT position, age, market_value_eur AS value,
                   log(1 + target_market_value_eur) - log(1 + market_value_eur) AS change
            FROM read_parquet(?)
            WHERE age BETWEEN ? AND ? AND market_value_eur > 0
            """,
            [str(path), MIN_AGE, MAX_AGE],
        ).df()
    curves: dict[str, list[dict]] = {}
    for label, part in [("All", frame)] + [(p, frame[frame["position"] == p])
                                           for p in POSITIONS]:
        rows = []
        for age, group in part.groupby("age"):
            if len(group) < MIN_ROWS:
                continue
            q25, q50, q75 = np.percentile(group["value"], [25, 50, 75])
            rows.append({
                "age": int(age), "n": len(group),
                "p25": int(q25), "p50": int(q50), "p75": int(q75),
                "share_up": _round((group["change"] > 0).mean()),
                "share_down": _round((group["change"] < 0).mean()),
                "median_change": _round(group["change"].median()),
            })
        curves[label] = rows
    return curves


def model_section(docs_dir: Path) -> dict | None:
    results_frames, rising_frames, boot_frames = [], [], []
    for name in ("model-comparison", "model-comparison-mae"):
        folder = docs_dir / name
        if (folder / "results.csv").is_file():
            results_frames.append(pd.read_csv(folder / "results.csv"))
        if (folder / "rising_rules.csv").is_file():
            rising_frames.append(pd.read_csv(folder / "rising_rules.csv"))
        if (folder / "bootstrap.csv").is_file():
            boot_frames.append(pd.read_csv(folder / "bootstrap.csv"))
    if not results_frames:
        return None
    results = pd.concat(results_frames).drop_duplicates(["fold", "model"], keep="last")
    folds = []
    for fold, group in results.groupby("fold", sort=True):
        persistence = group[group["model"] == "persistence"]
        row = {"fold": fold, "final": str(fold).startswith("final"),
               "n_test": int(group["n_test"].iloc[0]),
               "persistence_mae": _round(persistence["log_mae"].iloc[0]) if len(persistence)
               else None, "models": {}}
        for _, item in group[group["model"] != "persistence"].iterrows():
            row["models"][item["model"]] = {
                "mae": _round(item["log_mae"]),
                "skill": _round(item["skill_vs_persistence"]),
                "r2_log_change": _round(item["r2_log_change"]),
            }
        folds.append(row)
    folds.sort(key=lambda r: (r["final"], r["fold"]))

    rising = []
    if rising_frames:
        table = pd.concat(rising_frames)
        table = table[(table["model"] == CHOSEN_MODEL) & table["rule"].isin(RISING_RULES)]
        for fold, group in table.groupby("fold", sort=True):
            rising.append({"fold": fold, "final": str(fold).startswith("final"),
                           "rules": {r["rule"]: {
                               "excess_vs_peers": _round(r["mean_excess_vs_peers"]),
                               "share_rose": _round(r["share_rose"]),
                               "share_fell": _round(r["share_fell"]),
                               "mean_actual_change": _round(r["mean_actual_change"])}
                               for _, r in group.iterrows()}})
        rising.sort(key=lambda r: (r["final"], r["fold"]))
    bootstrap = {}
    if boot_frames:
        for _, r in pd.concat(boot_frames).iterrows():
            bootstrap[r["model"]] = {"low": _round(r["skill_ci_low"]),
                                     "high": _round(r["skill_ci_high"])}
    walk = [f for f in folds if not f["final"]]
    summary = {}
    models = sorted({m for f in walk for m in f["models"]})
    for model in models:
        skills = [f["models"][model]["skill"] for f in walk if model in f["models"]]
        summary[model] = {"mean_skill": _round(float(np.mean(skills))),
                          "worst_skill": _round(float(np.min(skills))),
                          "folds_positive": int(sum(s > 0 for s in skills)),
                          "folds": len(skills)}
    return {"chosen_model": CHOSEN_MODEL, "folds": folds, "summary": summary,
            "rising": rising, "bootstrap": bootstrap}


def build(gold_dir: Path, docs_dir: Path) -> Path:
    prediction_date = None
    valuations = gold_dir / "valuations.parquet"
    if valuations.is_file():
        with duckdb.connect(":memory:") as con:
            prediction_date = str(con.execute(
                "SELECT max(date) FROM read_parquet(?)", [str(valuations)]).fetchone()[0])
    insights = {"data_as_of": prediction_date, "age_curve": age_curve(gold_dir),
                "model": model_section(docs_dir)}
    out = gold_dir / "insights.json"
    out.write_text(json.dumps(insights, separators=(",", ":")), encoding="utf-8")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gold-dir", type=Path, default=Path("data/gold"))
    parser.add_argument("--docs-dir", type=Path, default=Path("docs"))
    args = parser.parse_args()
    out = build(args.gold_dir, args.docs_dir)
    print(f"Wrote {out} ({out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
