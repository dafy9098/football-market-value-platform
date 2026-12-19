"""Layer 3: read application data from the generated Gold Parquet tables."""

import json
import os
from pathlib import Path

import duckdb

from app.schemas import Metrics, Player, Prediction, Valuation

_DEFAULT_DATA_ROOT = Path(__file__).resolve().parents[3] / "data"
_PREDICTIONS: list[Prediction] = []


class DataUnavailableError(RuntimeError):
    """Raised when a required generated data artifact is missing or invalid."""


def _gold_dir() -> Path:
    return Path(os.environ.get("FOOTBALL_GOLD_DIR", _DEFAULT_DATA_ROOT / "gold"))


def _players_path() -> Path:
    path = _gold_dir() / "players.parquet"
    if not path.is_file():
        raise DataUnavailableError(
            f"Gold player table not found at {path}; run data_pipeline/build_gold.py first"
        )
    return path


def _valuations_path() -> Path:
    path = _gold_dir() / "valuations.parquet"
    if not path.is_file():
        raise DataUnavailableError(
            f"Gold valuation table not found at {path}; run data_pipeline/build_gold.py first"
        )
    return path


def _metrics_path() -> Path:
    return Path(
        os.environ.get(
            "FOOTBALL_METRICS_PATH", _DEFAULT_DATA_ROOT / "models" / "metrics.json"
        )
    )


def _player_from_row(row: tuple[object, ...]) -> Player:
    return Player(
        id=row[0],
        name=row[1],
        position=row[2],
        club=row[3],
        league=row[4],
        age=row[5],
        latest_market_value_eur=row[6],
    )


def read_players(search: str | None = None) -> list[Player]:
    path = _players_path()
    with duckdb.connect(":memory:") as connection:
        rows = connection.execute(
            """
            SELECT id, name, position, club, league, age, latest_market_value_eur
            FROM read_parquet(?)
            WHERE (? IS NULL OR contains(lower(name), lower(?)))
            ORDER BY id
            """,
            [str(path), search, search],
        ).fetchall()
    return [_player_from_row(row) for row in rows]


def read_player(player_id: int) -> Player | None:
    path = _players_path()
    with duckdb.connect(":memory:") as connection:
        row = connection.execute(
            """
            SELECT id, name, position, club, league, age, latest_market_value_eur
            FROM read_parquet(?)
            WHERE id = ?
            LIMIT 1
            """,
            [str(path), player_id],
        ).fetchone()
    return _player_from_row(row) if row is not None else None


def read_players_page(
    search: str | None = None, limit: int = 50, offset: int = 0
) -> tuple[list[Player], int]:
    path = _players_path()
    with duckdb.connect(":memory:") as connection:
        total = connection.execute(
            """
            SELECT count(*)
            FROM read_parquet(?)
            WHERE (? IS NULL OR contains(lower(name), lower(?)))
            """,
            [str(path), search, search],
        ).fetchone()[0]
        rows = connection.execute(
            """
            SELECT id, name, position, club, league, age, latest_market_value_eur
            FROM read_parquet(?)
            WHERE (? IS NULL OR contains(lower(name), lower(?)))
            ORDER BY latest_market_value_eur DESC, id
            LIMIT ? OFFSET ?
            """,
            [str(path), search, search, limit, offset],
        ).fetchall()
    return [_player_from_row(row) for row in rows], total


def read_valuations(player_id: int) -> list[Valuation]:
    path = _valuations_path()
    with duckdb.connect(":memory:") as connection:
        rows = connection.execute(
            """
            SELECT date, market_value_eur
            FROM read_parquet(?)
            WHERE player_id = ?
            ORDER BY date
            """,
            [str(path), player_id],
        ).fetchall()
    return [Valuation(date=row[0], market_value_eur=row[1]) for row in rows]


def write_prediction(prediction: Prediction) -> None:
    _PREDICTIONS.append(prediction)


def read_predictions(limit: int = 20) -> list[Prediction]:
    return list(reversed(_PREDICTIONS))[:limit]


def read_metrics() -> Metrics:
    path = _metrics_path()
    if not path.is_file():
        raise DataUnavailableError(
            f"Model metrics not found at {path}; run data_pipeline/train_model.py first"
        )
    with path.open(encoding="utf-8") as metrics_file:
        return Metrics.model_validate(json.load(metrics_file))
