"""LAYER 2: BUSINESS LOGIC.

Rules and calculations belong here. It only calls the data-access layer.
It must not know about HTTP; that is the controller's responsibility.
"""
from datetime import UTC, datetime

from app.data_access import player_repository as repo
from app.schemas import Metrics, Player, PlayerDetail, PlayerPage, Prediction

# Pemain dianggap "undervalued" bila prediksi >= 15% di atas nilai terakhir.
UNDERVALUED_THRESHOLD = 0.15
MODEL_VERSION = "baseline-v0"

class PlayerNotFoundError(Exception):
    pass


def list_players(search: str | None = None) -> list[Player]:
    return repo.read_players(search)

def list_players_page(
    search: str | None = None, limit: int = 50, offset: int = 0
) -> PlayerPage:
    items, total = repo.read_players_page(search, limit, offset)
    return PlayerPage(items=items, total=total, limit=limit, offset=offset)

def get_player_detail(player_id: int) -> PlayerDetail:
    player = repo.read_player(player_id)
    if player is None:
        raise PlayerNotFoundError(player_id)
    return PlayerDetail(**player.model_dump(), valuations=repo.read_valuations(player_id))


def _predict_value(player: Player) -> int:
    """Placeholder model: carry the latest valuation trend forward one step.

    Replace this with an MLflow model call when the model is ready.
    """
    history = repo.read_valuations(player.id)
    if len(history) < 2:
        return player.latest_market_value_eur
    last, previous = history[-1].market_value_eur, history[-2].market_value_eur
    return max(0, last + (last - previous) // 2)


def predict(player_id: int) -> Prediction:
    player = repo.read_player(player_id)
    if player is None:
        raise PlayerNotFoundError(player_id)
    predicted = _predict_value(player)
    last = player.latest_market_value_eur
    result = Prediction(
        player_id=player.id,
        player_name=player.name,
        predicted_value_eur=predicted,
        last_known_value_eur=last,
        difference_eur=predicted - last,
        is_undervalued=predicted >= last * (1 + UNDERVALUED_THRESHOLD),
        predicted_at=datetime.now(UTC),
        model_version=MODEL_VERSION,
    )
    repo.write_prediction(result)
    return result


def latest_predictions(limit: int = 20) -> list[Prediction]:
    return repo.read_predictions(limit)


def get_metrics() -> Metrics:
    return repo.read_metrics()
