"""Train and evaluate HistGradientBoosting against persistence on Gold features."""

import argparse
import json
from pathlib import Path

import duckdb
import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score

MODEL_NAME = "hist-gradient-boosting"
MODEL_FILENAME = "hist_gradient_boosting.joblib"


def _features(rows: list[tuple]) -> tuple[np.ndarray, np.ndarray]:
    age = np.asarray([row[2] for row in rows], dtype=float)
    current = np.asarray([row[3] for row in rows], dtype=float)
    previous = np.asarray([row[4] for row in rows], dtype=float)
    days_since_previous = np.asarray([row[5] for row in rows], dtype=float)
    log_current = np.log1p(current)
    log_change = log_current - np.log1p(previous)
    features = np.column_stack(
        [
            age,
            log_current,
            log_change,
            np.log1p(days_since_previous),
            age * log_change,
            log_current * log_change,
        ]
    )
    return features, log_current


def train_model(gold_dir: Path, model_dir: Path) -> dict[str, object]:
    features_path = gold_dir / "features.parquet"
    if not features_path.is_file():
        raise FileNotFoundError(
            f"Gold feature table not found at {features_path}; "
            "run data_pipeline/build_gold.py first"
        )

    with duckdb.connect(":memory:") as connection:
        rows = connection.execute(
            """
            SELECT valuation_date, target_date, age, market_value_eur,
                   previous_market_value_eur, days_since_previous_valuation,
                   target_market_value_eur
            FROM read_parquet(?)
            WHERE age IS NOT NULL AND market_value_eur >= 0
              AND previous_market_value_eur >= 0
              AND days_since_previous_valuation >= 0
              AND target_market_value_eur >= 0
            ORDER BY valuation_date
            """,
            [str(features_path)],
        ).fetchall()
    dates = sorted({row[1] for row in rows})
    if len(dates) < 2:
        raise ValueError("At least two distinct target dates are required for a time split")

    split_date = dates[max(1, min(len(dates) - 1, int(len(dates) * 0.8)))]
    train_rows = [row for row in rows if row[1] < split_date]
    test_rows = [row for row in rows if row[1] >= split_date]
    if not train_rows or len(test_rows) < 2:
        raise ValueError("Time split needs training rows and at least two test rows")

    x_train, _ = _features(train_rows)
    x_test, log_current_test = _features(test_rows)
    target_train = np.asarray([row[6] for row in train_rows], dtype=float)
    target_test = np.asarray([row[6] for row in test_rows], dtype=float)
    y_train_change = np.log1p(target_train) - np.log1p(
        np.asarray([row[3] for row in train_rows], dtype=float)
    )

    model = HistGradientBoostingRegressor(
        max_iter=150,
        max_leaf_nodes=31,
        l2_regularization=10,
        early_stopping=len(train_rows) > 10_000,
        random_state=42,
    )
    model.fit(x_train, y_train_change)
    model_log_predictions = np.maximum(0, log_current_test + model.predict(x_test))
    persistence_predictions = np.asarray(
        [row[3] for row in test_rows], dtype=float
    )
    target_test_log = np.log1p(target_test)
    persistence_log_predictions = np.log1p(persistence_predictions)
    mae_log = float(mean_absolute_error(target_test_log, model_log_predictions))
    persistence_mae_log = float(
        mean_absolute_error(target_test_log, persistence_log_predictions)
    )
    r2 = float(r2_score(target_test_log, model_log_predictions))
    persistence_r2 = float(r2_score(target_test_log, persistence_log_predictions))

    error_by_season: dict[str, float] = {}
    for year in sorted({str(row[1].year) for row in test_rows}):
        indexes = [index for index, row in enumerate(test_rows) if str(row[1].year) == year]
        error_by_season[year] = float(
            mean_absolute_error(
                target_test_log[indexes], model_log_predictions[indexes]
            )
        )

    model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_dir / MODEL_FILENAME)
    metrics: dict[str, object] = {
        "model_name": MODEL_NAME,
        "mae_log": mae_log,
        "r2": r2,
        "error_by_season": error_by_season,
        "persistence_baseline": {
            "mae_log": persistence_mae_log,
            "r2": persistence_r2,
        },
        "beats_persistence": mae_log < persistence_mae_log and r2 > persistence_r2,
        "split_date": split_date.isoformat(),
        "feature_columns": [
            "age",
            "log_market_value",
            "log_value_change",
            "log_days_since_previous_valuation",
            "age_x_log_value_change",
            "log_market_value_x_log_value_change",
        ],
    }
    (model_dir / "metrics.json").write_text(
        json.dumps(metrics, indent=2) + "\n", encoding="utf-8"
    )
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gold-dir", type=Path, default=Path("data/gold"))
    parser.add_argument("--model-dir", type=Path, default=Path("data/models"))
    args = parser.parse_args()
    metrics = train_model(args.gold_dir, args.model_dir)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
