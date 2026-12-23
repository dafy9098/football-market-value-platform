"""Train the production model: HistGradientBoosting with absolute-error loss + extra features.

Chosen from the walk-forward comparison (docs/model-comparison*). Steps:
  1. check run: fit on target_date < 2025-01-01, report skill vs persistence on 2025-2026;
  2. final fit: refit on every row and save the model plus the category mappings.
Writes data/models/hgb_mae_v2.joblib and data/models/metrics_v2.json. The v1 model and
metrics.json used by POST /predict are left untouched.
"""

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from evaluate_models import BASE_FEATURES, FINAL_START, add_features
from sklearn.ensemble import HistGradientBoostingRegressor

MODEL_NAME = "hgb-mae-extra-v2"
MODEL_FILENAME = "hgb_mae_v2.joblib"


def _model(seed: int = 42) -> HistGradientBoostingRegressor:
    return HistGradientBoostingRegressor(
        loss="absolute_error", max_iter=300, max_leaf_nodes=31, l2_regularization=10.0,
        early_stopping=True, random_state=seed)


def train(gold_dir: Path, model_dir: Path) -> dict[str, object]:
    path = gold_dir / "features_v2.parquet"
    if not path.is_file():
        raise FileNotFoundError(f"{path} not found; run build_features_v2.py first")
    df = pd.read_parquet(path)
    df["target_date"] = pd.to_datetime(df["target_date"])
    df = df[df["age"].notna() & (df["market_value_eur"] >= 0)
            & (df["previous_market_value_eur"] >= 0)
            & (df["days_since_previous_valuation"] >= 0)
            & (df["target_market_value_eur"] >= 0)]
    df, extra, categories = add_features(df)
    df["y"] = np.log1p(df["target_market_value_eur"].astype(float)) - df["log_value"]
    columns = BASE_FEATURES + extra

    train, test = df[df["target_date"] < FINAL_START], df[df["target_date"] >= FINAL_START]
    check: dict[str, float] = {}
    if len(train) > 1000 and len(test) > 100:
        pred = _model().fit(train[columns].astype(float), train["y"]).predict(
            test[columns].astype(float))
        mae = float(np.mean(np.abs(test["y"].to_numpy() - pred)))
        persistence = float(np.mean(np.abs(test["y"].to_numpy())))
        check = {"mae_log": mae, "persistence_mae_log": persistence,
                 "skill_vs_persistence": 1 - mae / persistence, "n_test": len(test)}

    model = _model().fit(df[columns].astype(float), df["y"])
    model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_dir / MODEL_FILENAME)
    metrics = {
        "model_name": MODEL_NAME, "loss": "absolute_error",
        "feature_columns": columns, "categories": categories,
        "n_rows_final_fit": len(df),
        "check_2025_2026": check,
        "note": "Final model is refit on all rows; the check used rows before 2025 only.",
    }
    (model_dir / "metrics_v2.json").write_text(json.dumps(metrics, indent=2) + "\n",
                                               encoding="utf-8")
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gold-dir", type=Path, default=Path("data/gold"))
    parser.add_argument("--model-dir", type=Path, default=Path("data/models"))
    args = parser.parse_args()
    metrics = train(args.gold_dir, args.model_dir)
    print(json.dumps({k: v for k, v in metrics.items() if k != "categories"}, indent=2))


if __name__ == "__main__":
    main()
