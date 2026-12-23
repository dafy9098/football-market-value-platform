"""Batch scoring with the v2 model: writes data/gold/predictions.parquet.

Needs scoring_v2.parquet (build_features_v2.py), the v2 model (train_model_v2.py) and the
Gold players/valuations tables. The Rising flag logic is shared with score_players.py.
"""

import argparse
import json
from pathlib import Path

import duckdb
import joblib
import numpy as np
import pandas as pd
from evaluate_models import add_features
from score_players import apply_peer_flags


def score(gold_dir: Path, model_dir: Path, out_path: Path) -> pd.DataFrame:
    metrics = json.loads((model_dir / "metrics_v2.json").read_text(encoding="utf-8"))
    model = joblib.load(model_dir / "hgb_mae_v2.joblib")
    rows = pd.read_parquet(gold_dir / "scoring_v2.parquet")
    rows = rows[rows["age"].notna()].reset_index(drop=True)
    features, _, _ = add_features(rows, metrics["categories"])
    columns = metrics["feature_columns"]
    missing = [c for c in columns if c not in features.columns]
    if missing:
        raise ValueError(f"scoring rows lack model features: {missing}")
    change = model.predict(features[columns].astype(float))
    predicted = np.maximum(0, np.rint(np.expm1(features["log_value"] + change))).astype("int64")

    with duckdb.connect(":memory:") as con:
        players = con.execute(
            "SELECT id AS player_id, position, league FROM read_parquet(?)",
            [str(gold_dir / "players.parquet")]).df()
    frame = pd.DataFrame({
        "player_id": features["player_id"], "age": features["age"],
        "as_of_date": pd.to_datetime(features["valuation_date"]),
        "last_value": features["market_value_eur"].astype(float),
        "predicted_value": predicted,
    })
    frame["log_growth"] = np.log1p(frame["predicted_value"]) - np.log1p(frame["last_value"])
    frame = frame.merge(players, on="player_id", how="inner")
    result = apply_peer_flags(frame, metrics["model_name"])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    result.to_parquet(out_path, index=False)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gold-dir", type=Path, default=Path("data/gold"))
    parser.add_argument("--model-dir", type=Path, default=Path("data/models"))
    args = parser.parse_args()
    result = score(args.gold_dir, args.model_dir, args.gold_dir / "predictions.parquet")
    print(f"{len(result):,} players scored; Rising: {(result.flag == 'Rising').sum():,}")


if __name__ == "__main__":
    main()
