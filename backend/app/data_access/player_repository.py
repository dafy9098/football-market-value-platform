"""Layer 3: read application data from the generated Gold Parquet tables."""

import json
import os
from pathlib import Path

import duckdb

from app.schemas import Metrics, Player, Prediction, Valuation

_BACKEND_DIR = Path(__file__).resolve().parents[2]


def _find_data_root() -> Path:
    """Local runs use <repo>/data; a deployed bundle ships backend/deploy_data instead."""
    local = _BACKEND_DIR.parent / "data"
    if (local / "gold").is_dir():
        return local
    return _BACKEND_DIR / "deploy_data"


_DEFAULT_DATA_ROOT = _find_data_root()


def default_data_root() -> Path:
    return _DEFAULT_DATA_ROOT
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


_PROFILE_COLUMNS = (
    "image_url",
    "height_cm",
    "foot",
    "citizenship",
    "sub_position",
    "contract_expires",
    "peak_value_eur",
)
_PREDICTION_COLUMNS = ("predicted_value_eur", "excess_growth", "flag")


def _predictions_path() -> Path:
    return Path(os.environ.get("FOOTBALL_PREDICTIONS_PATH", _gold_dir() / "predictions.parquet"))


def _select_players(
    connection: duckdb.DuckDBPyConnection,
    where: str = "",
    params: list[object] | None = None,
    tail: str = "",
    tail_params: list[object] | None = None,
) -> list[Player]:
    """Read players; optional profile columns and the predictions table are used when present."""
    players_path = _players_path()
    available = {
        row[0]
        for row in connection.execute(
            "DESCRIBE SELECT * FROM read_parquet(?)", [str(players_path)]
        ).fetchall()
    }
    select = [
        "p.id",
        "p.name",
        "p.position",
        "p.club",
        "p.league",
        "p.age",
        "p.latest_market_value_eur",
    ]
    select += [f"p.{c}" if c in available else f"NULL AS {c}" for c in _PROFILE_COLUMNS]
    source = "read_parquet(?) p"
    arguments: list[object] = [str(players_path)]
    predictions_path = _predictions_path()
    if predictions_path.is_file():
        select += [f"pr.{c}" for c in _PREDICTION_COLUMNS]
        source += " LEFT JOIN read_parquet(?) pr ON pr.player_id = p.id"
        arguments.append(str(predictions_path))
    else:
        select += [f"NULL AS {c}" for c in _PREDICTION_COLUMNS]
    cursor = connection.execute(
        f"SELECT {', '.join(select)} FROM {source} {where} {tail}",
        arguments + (params or []) + (tail_params or []),
    )
    names = [column[0] for column in cursor.description]
    return [Player(**dict(zip(names, row, strict=True))) for row in cursor.fetchall()]


_SEARCH = "WHERE (? IS NULL OR contains(lower(p.name), lower(?)))"


def read_players(search: str | None = None) -> list[Player]:
    with duckdb.connect(":memory:") as connection:
        return _select_players(connection, _SEARCH, [search, search], "ORDER BY p.id")


def read_player(player_id: int) -> Player | None:
    with duckdb.connect(":memory:") as connection:
        rows = _select_players(connection, "WHERE p.id = ?", [player_id], "LIMIT 1")
    return rows[0] if rows else None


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
        items = _select_players(
            connection,
            _SEARCH,
            [search, search],
            "ORDER BY p.latest_market_value_eur DESC, p.id LIMIT ? OFFSET ?",
            [limit, offset],
        )
    return items, total


def read_flag(player_id: int) -> tuple[str, float | None] | None:
    """Flag and excess growth from the batch predictions table, if it exists."""
    path = _predictions_path()
    if not path.is_file():
        return None
    with duckdb.connect(":memory:") as connection:
        row = connection.execute(
            "SELECT flag, excess_growth FROM read_parquet(?) WHERE player_id = ? LIMIT 1",
            [str(path), player_id],
        ).fetchone()
    return (row[0], row[1]) if row is not None else None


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
