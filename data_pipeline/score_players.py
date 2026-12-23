"""Batch scoring: predict the next valuation for every player and flag "Rising" players.

Reads the Gold tables and the trained model, writes data/gold/predictions.parquet.
The API only reads this table, so it never has to load the model per request.

Flag rule (see docs/DESIGN.md, section 8):
  peer group     = position x age band x league tier
  excess_growth  = predicted log growth - median predicted log growth of the peer group
  Rising         = top 15% of excess_growth inside the peer group, and the player has
                   a value >= EUR 500k, and a predicted increase. Peer groups use
                   active players only (a valuation in the last 18 months of the data).
"""

import argparse
import json
from pathlib import Path

import duckdb
import joblib
import numpy as np
import pandas as pd

TOP_LEAGUES = {"GB1", "ES1", "L1", "IT1", "FR1"}
RISING_PERCENTILE = 0.85
MIN_VALUE_EUR = 500_000
MAX_STALENESS_DAYS = 548


def _age_band(age: pd.Series) -> pd.Series:
    bands = pd.cut(age, bins=[-1, 21, 25, 29, 200], labels=["<=21", "22-25", "26-29", "30+"])
    return bands.astype(str)


def apply_peer_flags(frame: pd.DataFrame, model_version: str) -> pd.DataFrame:
    """Add peer statistics and the Rising flag; return the predictions table.

    `frame` needs: player_id, position, league, age, as_of_date, last_value,
    predicted_value (EUR) and log_growth (log1p(predicted) - log1p(last_value)).
    """
    frame["age_band"] = _age_band(frame["age"])
    frame["league_tier"] = np.where(frame["league"].isin(TOP_LEAGUES), "top5", "other")
    keys = ["position", "age_band", "league_tier"]
    frame["peer_group"] = frame[keys].agg(" | ".join, axis=1)

    # Peers are active players only: a valuation in the last 18 months of the data.
    reference = pd.to_datetime(frame["as_of_date"]).max()
    age_days = (reference - pd.to_datetime(frame["as_of_date"])).dt.days
    frame["active"] = age_days <= MAX_STALENESS_DAYS
    active = frame[frame["active"]]
    grouped = active.groupby(keys)["log_growth"]
    frame["peer_size"] = 0
    frame["excess_growth"] = np.nan
    frame["peer_percentile"] = np.nan
    frame.loc[active.index, "peer_size"] = grouped.transform("size")
    frame.loc[active.index, "excess_growth"] = active["log_growth"] - grouped.transform("median")
    frame.loc[active.index, "peer_percentile"] = grouped.rank(pct=True)

    eligible = (
        frame["active"]
        & (frame["last_value"] >= MIN_VALUE_EUR)
        & (frame["peer_size"] >= 20)
        & (frame["predicted_value"] > frame["last_value"])
    )
    is_rising = eligible & (frame["peer_percentile"] >= RISING_PERCENTILE)
    frame["flag"] = np.where(is_rising, "Rising", "Steady")

    frame["model_version"] = model_version
    columns = ["player_id", "as_of_date", "last_value", "predicted_value", "excess_growth",
               "flag", "peer_group", "peer_size", "model_version"]
    return frame[columns].rename(
        columns={"last_value": "last_value_eur", "predicted_value": "predicted_value_eur"}
    )


def score(
    gold_dir: Path, model_dir: Path, model_file: str, out_path: Path
) -> pd.DataFrame:
    with duckdb.connect(":memory:") as connection:
        frame = connection.execute(
            """
            WITH ranked AS (
                SELECT player_id, date, market_value_eur,
                       lag(market_value_eur) OVER w AS previous_value,
                       lag(date) OVER w AS previous_date,
                       row_number() OVER (PARTITION BY player_id ORDER BY date DESC) AS rn
                FROM read_parquet(?)
                WINDOW w AS (PARTITION BY player_id ORDER BY date)
            )
            SELECT p.id AS player_id, p.position, p.league, p.age,
                   r.date AS as_of_date, r.market_value_eur AS last_value,
                   coalesce(r.previous_value, r.market_value_eur) AS previous_value,
                   coalesce(date_diff('day', r.previous_date, r.date), 0) AS days_since_previous
            FROM ranked r JOIN read_parquet(?) p ON p.id = r.player_id
            WHERE r.rn = 1
            """,
            [str(gold_dir / "valuations.parquet"), str(gold_dir / "players.parquet")],
        ).df()

    log_value = np.log1p(frame["last_value"].to_numpy(dtype=float))
    log_change = log_value - np.log1p(frame["previous_value"].to_numpy(dtype=float))
    age = frame["age"].to_numpy(dtype=float)
    features = np.column_stack(
        [
            age,
            log_value,
            log_change,
            np.log1p(frame["days_since_previous"].to_numpy(dtype=float)),
            age * log_change,
            log_value * log_change,
        ]
    )
    model = joblib.load(model_dir / model_file)
    growth = model.predict(features)
    predicted = np.maximum(0, np.rint(np.expm1(log_value + growth))).astype("int64")
    # Same log-growth definition for the flag (log1p scale, floor at 0 as in the API).
    frame["predicted_value"] = predicted
    frame["log_growth"] = np.log1p(predicted) - log_value

    metrics = json.loads((model_dir / "metrics.json").read_text(encoding="utf-8"))
    result = apply_peer_flags(frame, metrics["model_name"])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    result.to_parquet(out_path, index=False)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gold-dir", type=Path, default=Path("data/gold"))
    parser.add_argument("--model-dir", type=Path, default=Path("data/models"))
    parser.add_argument("--model-file", default="hist_gradient_boosting.joblib")
    args = parser.parse_args()
    out_path = args.gold_dir / "predictions.parquet"
    result = score(args.gold_dir, args.model_dir, args.model_file, out_path)
    print(f"{len(result):,} players scored; Rising: {(result.flag == 'Rising').sum():,}")


if __name__ == "__main__":
    main()
