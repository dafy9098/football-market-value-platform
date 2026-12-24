"""Layer 3: read application data from the generated Gold Parquet tables."""

import json
import math
import os
import re
from pathlib import Path

import duckdb

from app.schemas import (
    AttributeGroup,
    AttributeValue,
    ClubSeason,
    FcRatings,
    Meta,
    Metrics,
    Player,
    Prediction,
    RecentForm,
    Valuation,
    ValueRank,
)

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
_PREDICTION_COLUMNS = (
    "predicted_value_eur", "excess_growth", "flag", "peer_group", "peer_size"
)


def _predictions_path() -> Path:
    return Path(os.environ.get("FOOTBALL_PREDICTIONS_PATH", _gold_dir() / "predictions.parquet"))


def _insights_path() -> Path:
    return Path(os.environ.get("FOOTBALL_INSIGHTS_PATH", _gold_dir() / "insights.json"))


def _columns_of(connection: duckdb.DuckDBPyConnection, path: Path) -> set[str]:
    return {
        row[0]
        for row in connection.execute(
            "DESCRIBE SELECT * FROM read_parquet(?)", [str(path)]
        ).fetchall()
    }


def _player_source(
    connection: duckdb.DuckDBPyConnection,
) -> tuple[list[str], str, list[object], bool]:
    """Select list, FROM clause and its arguments; optional columns become NULL when absent."""
    players_path = _players_path()
    available = _columns_of(connection, players_path)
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
    has_predictions = predictions_path.is_file()
    if has_predictions:
        predicted = _columns_of(connection, predictions_path)
        select += [
            f"pr.{c}" if c in predicted else f"NULL AS {c}" for c in _PREDICTION_COLUMNS
        ]
        source += " LEFT JOIN read_parquet(?) pr ON pr.player_id = p.id"
        arguments.append(str(predictions_path))
    else:
        select += [f"NULL AS {c}" for c in _PREDICTION_COLUMNS]
    return select, source, arguments, has_predictions


def _select_players(
    connection: duckdb.DuckDBPyConnection,
    where: str = "",
    params: list[object] | None = None,
    tail: str = "",
    tail_params: list[object] | None = None,
) -> list[Player]:
    """Read players; optional profile columns and the predictions table are used when present."""
    select, source, arguments, _ = _player_source(connection)
    cursor = connection.execute(
        f"SELECT {', '.join(select)} FROM {source} {where} {tail}",
        arguments + (params or []) + (tail_params or []),
    )
    names = [column[0] for column in cursor.description]
    return [Player(**dict(zip(names, row, strict=True))) for row in cursor.fetchall()]


_SEARCH = "WHERE (? IS NULL OR contains(lower(p.name), lower(?)))"

_SORTS = {
    "value": "p.latest_market_value_eur DESC, p.id",
    "excess": "pr.excess_growth DESC NULLS LAST, p.latest_market_value_eur DESC, p.id",
    "growth": (
        "(pr.predicted_value_eur - p.latest_market_value_eur) * 1.0 "
        "/ greatest(p.latest_market_value_eur, 1) DESC NULLS LAST, p.id"
    ),
    "age": "p.age ASC, p.latest_market_value_eur DESC, p.id",
    "name": "p.name ASC, p.id",
}


def read_players(search: str | None = None) -> list[Player]:
    with duckdb.connect(":memory:") as connection:
        return _select_players(connection, _SEARCH, [search, search], "ORDER BY p.id")


def read_player(player_id: int) -> Player | None:
    with duckdb.connect(":memory:") as connection:
        rows = _select_players(connection, "WHERE p.id = ?", [player_id], "LIMIT 1")
    return rows[0] if rows else None


def read_players_page(
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
    *,
    flag: str | None = None,
    position: str | None = None,
    league: str | None = None,
    age_min: int | None = None,
    age_max: int | None = None,
    sort: str = "value",
) -> tuple[list[Player], int]:
    conditions = ["(? IS NULL OR contains(lower(p.name), lower(?)))"]
    params: list[object] = [search, search]
    if position:
        conditions.append("lower(p.position) = lower(?)")
        params.append(position)
    if league:
        conditions.append("p.league = ?")
        params.append(league)
    if age_min is not None:
        conditions.append("p.age >= ?")
        params.append(age_min)
    if age_max is not None:
        conditions.append("p.age <= ?")
        params.append(age_max)
    order = _SORTS.get(sort, _SORTS["value"])
    with duckdb.connect(":memory:") as connection:
        select, source, arguments, has_predictions = _player_source(connection)
        if flag:
            conditions.append("pr.flag = ?" if has_predictions else "FALSE")
            if has_predictions:
                params.append(flag)
        if not has_predictions:
            order = _SORTS["value"] if sort in ("excess", "growth") else order
        where = "WHERE " + " AND ".join(conditions)
        total = connection.execute(
            f"SELECT count(*) FROM {source} {where}", arguments + params
        ).fetchone()[0]
        cursor = connection.execute(
            f"SELECT {', '.join(select)} FROM {source} {where} ORDER BY {order} LIMIT ? OFFSET ?",
            arguments + params + [limit, offset],
        )
        names = [column[0] for column in cursor.description]
        items = [Player(**dict(zip(names, row, strict=True))) for row in cursor.fetchall()]
    return items, total


def read_meta() -> Meta:
    with duckdb.connect(":memory:") as connection:
        players_total = connection.execute(
            "SELECT count(*) FROM read_parquet(?)", [str(_players_path())]
        ).fetchone()[0]
        data_as_of = connection.execute(
            "SELECT max(date) FROM read_parquet(?)", [str(_valuations_path())]
        ).fetchone()[0]
        scored = rising = 0
        version = None
        predictions = _predictions_path()
        if predictions.is_file():
            columns = _columns_of(connection, predictions)
            scored, rising = connection.execute(
                "SELECT count(*), count(*) FILTER (WHERE flag = 'Rising') FROM read_parquet(?)",
                [str(predictions)],
            ).fetchone()
            if "model_version" in columns:
                row = connection.execute(
                    "SELECT any_value(model_version) FROM read_parquet(?)", [str(predictions)]
                ).fetchone()
                version = row[0] if row else None
    return Meta(
        data_as_of=data_as_of,
        players_total=players_total,
        players_scored=scored,
        rising_total=rising,
        model_version=version,
    )


def read_insights() -> dict:
    path = _insights_path()
    if not path.is_file():
        raise DataUnavailableError(
            f"Insights file not found at {path}; run data_pipeline/build_insights.py first"
        )
    with path.open(encoding="utf-8") as insights_file:
        return json.load(insights_file)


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


_MIN_MINUTES_PER_90 = 450


def _profile_path(name: str) -> Path:
    path = _gold_dir() / name
    if not path.is_file():
        raise DataUnavailableError(
            f"{name} not found at {path}; run data_pipeline/build_player_profiles.py first"
        )
    return path


def read_recent_form(player_id: int) -> RecentForm | None:
    path = _profile_path("player_recent.parquet")
    with duckdb.connect(":memory:") as connection:
        row = connection.execute(
            "SELECT games, minutes, goals, assists FROM read_parquet(?) "
            "WHERE player_id = ? LIMIT 1",
            [str(path), player_id],
        ).fetchone()
    if row is None:
        return None
    games, minutes, goals, assists = (int(v or 0) for v in row)
    enough = minutes >= _MIN_MINUTES_PER_90
    return RecentForm(
        games=games,
        minutes=minutes,
        goals=goals,
        assists=assists,
        goals_per_90=round(goals * 90 / minutes, 2) if enough else None,
        assists_per_90=round(assists * 90 / minutes, 2) if enough else None,
    )


def read_club_seasons(player_id: int) -> list[ClubSeason]:
    path = _profile_path("player_seasons.parquet")
    with duckdb.connect(":memory:") as connection:
        rows = connection.execute(
            """
            SELECT season, club, value_eur, fee_eur, fee_note, games, minutes, goals, assists
            FROM read_parquet(?)
            WHERE player_id = ?
            ORDER BY season_start DESC, minutes DESC
            """,
            [str(path), player_id],
        ).fetchall()
    return [
        ClubSeason(
            season=r[0], club=r[1], value_eur=r[2], fee_eur=r[3], fee_note=r[4],
            games=int(r[5] or 0),
            minutes=int(r[6] or 0),
            goals=int(r[7] or 0),
            assists=int(r[8] or 0),
        )
        for r in rows
    ]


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


def _split_list(value: object) -> list[str]:
    if not isinstance(value, str):
        return []
    return [part.strip() for part in re.split(r"[,;|]", value) if part.strip()]


def _optional_int(value: object) -> int | None:
    return None if value is None or value != value else int(value)  # NaN != NaN


def read_fc_ratings(player_id: int) -> FcRatings | None:
    """Optional table: a missing file or an unmatched player simply has no ratings."""
    path = _gold_dir() / "player_ratings.parquet"
    if not path.is_file():
        return None
    with duckdb.connect(":memory:") as connection:
        cursor = connection.execute(
            "SELECT * FROM read_parquet(?) WHERE player_id = ? LIMIT 1", [str(path), player_id]
        )
        row = cursor.fetchone()
        names = [column[0] for column in cursor.description]
    if row is None:
        return None
    data = dict(zip(names, row, strict=True))
    positions = _split_list(data.get("positions"))
    groups: dict[str, list[AttributeValue]] = {}
    for column, value in data.items():
        if not column.startswith("attr__") or _optional_int(value) is None:
            continue
        _, group, label = column.split("__", 2)
        groups.setdefault(group, []).append(
            AttributeValue(name=label.replace("_", " ").title(), value=int(value))
        )
    attributes = [
        AttributeGroup(group=group.title(), items=items)
        for group, items in groups.items()
        if group != "goalkeeping" or "GK" in positions
    ]
    return FcRatings(
        pace=data["pace"],
        shooting=data["shooting"],
        passing=data["passing"],
        dribbling=data["dribbling"],
        defending=data["defending"],
        physical=data["physical"],
        overall=_optional_int(data.get("overall")),
        matched_by=data["matched_by"],
        potential=_optional_int(data.get("potential")),
        skill_moves=_optional_int(data.get("skill_moves")),
        weak_foot=_optional_int(data.get("weak_foot")),
        preferred_foot=data.get("preferred_foot") or None,
        work_rate=data.get("work_rate") or None,
        positions=positions,
        traits=_split_list(data.get("traits")),
        attributes=attributes,
    )


def read_value_rank(player_id: int) -> ValueRank | None:
    """Rank of the latest value inside the player's peer group (needs batch predictions)."""
    predictions = _predictions_path()
    if not predictions.is_file():
        return None
    with duckdb.connect(":memory:") as connection:
        if "peer_group" not in _columns_of(connection, predictions):
            return None
        row = connection.execute(
            """
            WITH peers AS (
                SELECT p.id, p.latest_market_value_eur AS value, q.peer_group
                FROM read_parquet(?) p JOIN read_parquet(?) q ON q.player_id = p.id
                WHERE q.peer_group IS NOT NULL
            ), me AS (SELECT value, peer_group FROM peers WHERE id = ?)
            SELECT me.peer_group,
                   (SELECT count(*) FROM peers WHERE peers.peer_group = me.peer_group
                      AND peers.value > me.value) + 1 AS rank,
                   (SELECT count(*) FROM peers WHERE peers.peer_group = me.peer_group) AS size
            FROM me
            """,
            [str(_players_path()), str(predictions), player_id],
        ).fetchone()
    if row is None:
        return None
    group, rank, size = row[0], int(row[1]), int(row[2])
    top_percent = max(1, math.ceil(rank * 100 / size))
    return ValueRank(rank=rank, peer_size=size, peer_group=group, top_percent=top_percent)
