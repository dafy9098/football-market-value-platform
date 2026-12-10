import json
import math
from pathlib import Path

import duckdb
import joblib
import pytest
from sklearn.dummy import DummyRegressor


def _copy_table(connection: duckdb.DuckDBPyConnection, table: str, path: Path) -> None:
    escaped_path = str(path).replace("'", "''")
    connection.execute(f"COPY {table} TO '{escaped_path}' (FORMAT PARQUET)")


@pytest.fixture(autouse=True)
def clear_predictions():
    from app.data_access import player_repository

    player_repository._PREDICTIONS.clear()
    yield
    player_repository._PREDICTIONS.clear()


@pytest.fixture(autouse=True)
def application_artifacts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    gold_dir = tmp_path / "gold"
    model_dir = tmp_path / "models"
    gold_dir.mkdir()
    model_dir.mkdir()
    connection = duckdb.connect(":memory:")
    connection.execute(
        """
        CREATE TABLE players (
            id BIGINT, name VARCHAR, position VARCHAR, club VARCHAR, league VARCHAR,
            age INTEGER, latest_market_value_eur BIGINT
        )
        """
    )
    connection.execute(
        """
        INSERT INTO players VALUES
            (1, 'Pemain A', 'Attack', 'Club A', 'League A', 22, 20000000),
            (2, 'Pemain B', 'Midfield', 'Club B', 'League B', 27, 8000000),
            (3, 'Pemain C', 'Defender', 'Club C', 'League A', 31, 3000000)
        """
    )
    connection.execute(
        """
        CREATE TABLE valuations (
            player_id BIGINT, date DATE, market_value_eur BIGINT
        )
        """
    )
    connection.execute(
        """
        INSERT INTO valuations VALUES
            (1, '2024-06-01', 12000000), (1, '2025-06-01', 20000000),
            (2, '2024-06-01', 9000000), (2, '2025-06-01', 8000000),
            (3, '2024-06-01', 4000000), (3, '2025-06-01', 3000000)
        """
    )
    _copy_table(connection, "players", gold_dir / "players.parquet")
    _copy_table(connection, "valuations", gold_dir / "valuations.parquet")
    connection.close()

    predicted_log_change = math.log1p(30000000) - math.log1p(20000000)
    model = DummyRegressor(strategy="constant", constant=predicted_log_change)
    model.fit([[22, 20, 0.5, 365, 11, 10]], [predicted_log_change])
    model_path = model_dir / "hist_gradient_boosting.joblib"
    joblib.dump(model, model_path)
    metrics_path = model_dir / "metrics.json"
    metrics_path.write_text(
        json.dumps(
            {
                "model_name": "hist-gradient-boosting",
                "mae_log": 0.1,
                "r2": 0.8,
                "error_by_season": {"2025": 0.1},
                "persistence_baseline": {"mae_log": 0.2, "r2": 0.7},
                "beats_persistence": True,
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("FOOTBALL_GOLD_DIR", str(gold_dir))
    monkeypatch.setenv("FOOTBALL_MODEL_PATH", str(model_path))
    monkeypatch.setenv("FOOTBALL_METRICS_PATH", str(metrics_path))
