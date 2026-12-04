"""LAYER 3: DATA ACCESS.

The only place that knows where the data comes from.
Currently: fake sample data in memory.
Future: update the functions to read the Gold table (Delta/Parquet or PostgreSQL).
The layers above do not need to change if the function signatures remain the same.
"""

from datetime import date

from app.schemas import Metrics, Player, Prediction, Valuation

# --- DATA CONTOH (hapus saat DB asli siap) -------------------------------

_PLAYERS: list[Player] = [
    Player(id=1, name="Contoh Pemain A", position="Attack", club="Klub X",
           league="Liga 1", age=22, latest_market_value_eur=20_000_000),
    Player(id=2, name="Contoh Pemain B", position="Midfield", club="Klub Y",
           league="Liga 2", age=27, latest_market_value_eur=8_000_000),
    Player(id=3, name="Contoh Pemain C", position="Defender", club="Klub Z",
           league="Liga 1", age=31, latest_market_value_eur=3_000_000),
]

_VALUATIONS: dict[int, list[Valuation]] = {
    1: [Valuation(date=date(2024, 6, 1), market_value_eur=12_000_000),
        Valuation(date=date(2025, 6, 1), market_value_eur=20_000_000)],
    2: [Valuation(date=date(2024, 6, 1), market_value_eur=9_000_000),
        Valuation(date=date(2025, 6, 1), market_value_eur=8_000_000)],
    3: [Valuation(date=date(2024, 6, 1), market_value_eur=4_000_000),
        Valuation(date=date(2025, 6, 1), market_value_eur=3_000_000)],
}

_PREDICTIONS: list[Prediction] = []

# --- FUNGSI BACA / TULIS (kontrak layer ini) -----------------------------


def read_players(search: str | None = None) -> list[Player]:
    if not search:
        return list(_PLAYERS)
    key = search.lower()
    return [p for p in _PLAYERS if key in p.name.lower()]


def read_player(player_id: int) -> Player | None:
    return next((p for p in _PLAYERS if p.id == player_id), None)

def read_players_page(
    search: str | None = None, limit: int = 50, offset: int = 0
) -> tuple[list[Player], int]:
    matches = read_players(search)
    return matches[offset : offset + limit], len(matches)

def read_valuations(player_id: int) -> list[Valuation]:
    return list(_VALUATIONS.get(player_id, []))


def write_prediction(prediction: Prediction) -> None:
    _PREDICTIONS.append(prediction)


def read_predictions(limit: int = 20) -> list[Prediction]:
    return list(reversed(_PREDICTIONS))[:limit]


def read_metrics() -> Metrics:
    return Metrics(
        model_name="contoh-baseline",
        mae_log=0.49,
        r2=0.72,
        error_by_season={"2023": 0.52, "2024": 0.49, "2025": 0.47},
    )
