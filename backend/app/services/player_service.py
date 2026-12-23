"""LAYER 2: BUSINESS LOGIC.

Rules and calculations belong here. It only calls the data-access layer.
It must not know about HTTP; that is the controller's responsibility.
"""
import math
import os
from datetime import UTC, datetime
from pathlib import Path

import joblib

from app.data_access import player_repository as repo
from app.schemas import (
    Meta,
    Metrics,
    Player,
    PlayerDetail,
    PlayerPage,
    PlayerProfile,
    Prediction,
)

# Pemain dianggap "undervalued" bila prediksi >= 15% di atas nilai terakhir.
UNDERVALUED_THRESHOLD = 0.15
_DEFAULT_MODEL_PATH = repo.default_data_root() / "models" / "hist_gradient_boosting.joblib"


class ModelUnavailableError(RuntimeError):
    """Raised when a trained model artifact is not available."""

class PlayerNotFoundError(Exception):
    pass


def list_players(search: str | None = None) -> list[Player]:
    return repo.read_players(search)

def list_players_page(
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
) -> PlayerPage:
    items, total = repo.read_players_page(
        search, limit, offset, flag=flag, position=position, league=league,
        age_min=age_min, age_max=age_max, sort=sort,
    )
    return PlayerPage(items=items, total=total, limit=limit, offset=offset)


def get_meta() -> Meta:
    return repo.read_meta()


def get_insights() -> dict:
    return repo.read_insights()

def get_player_profile(player_id: int) -> PlayerProfile:
    if repo.read_player(player_id) is None:
        raise PlayerNotFoundError(player_id)
    return PlayerProfile(
        player_id=player_id,
        recent=repo.read_recent_form(player_id),
        clubs=repo.read_club_seasons(player_id),
        value_rank=repo.read_value_rank(player_id),
        ratings=repo.read_fc_ratings(player_id),
    )


def get_player_detail(player_id: int) -> PlayerDetail:
    player = repo.read_player(player_id)
    if player is None:
        raise PlayerNotFoundError(player_id)
    return PlayerDetail(**player.model_dump(), valuations=repo.read_valuations(player_id))


def _predict_value(player: Player) -> int:
    model_path = Path(os.environ.get("FOOTBALL_MODEL_PATH", _DEFAULT_MODEL_PATH))
    if not model_path.is_file():
        raise ModelUnavailableError(
            f"Trained model not found at {model_path}; run data_pipeline/train_model.py first"
        )
    history = repo.read_valuations(player.id)
    latest_value = player.latest_market_value_eur
    previous_value = history[-2].market_value_eur if len(history) > 1 else latest_value
    days_since_previous = (
        (history[-1].date - history[-2].date).days if len(history) > 1 else 0
    )
    log_value = math.log1p(latest_value)
    log_change = log_value - math.log1p(previous_value)
    features = [
        [
            player.age,
            log_value,
            log_change,
            math.log1p(max(days_since_previous, 0)),
            player.age * log_change,
            log_value * log_change,
        ]
    ]
    model = joblib.load(model_path)
    predicted_log_change = model.predict(features)[0]
    return max(0, round(math.expm1(log_value + float(predicted_log_change))))


def predict(player_id: int) -> Prediction:
    player = repo.read_player(player_id)
    if player is None:
        raise PlayerNotFoundError(player_id)
    predicted = _predict_value(player)
    last = player.latest_market_value_eur
    rating = repo.read_flag(player.id)
    if rating is None:  # no batch predictions table yet: fall back to the simple +15% rule
        flag = "Rising" if predicted >= last * (1 + UNDERVALUED_THRESHOLD) else "Steady"
        excess_growth = None
    else:
        flag, excess_growth = rating
    result = Prediction(
        player_id=player.id,
        player_name=player.name,
        predicted_value_eur=predicted,
        last_known_value_eur=last,
        difference_eur=predicted - last,
        is_undervalued=flag == "Rising",
        flag=flag,
        excess_growth=excess_growth,
        predicted_at=datetime.now(UTC),
        model_version=repo.read_metrics().model_name,
    )
    repo.write_prediction(result)
    return result


def latest_predictions(limit: int = 20) -> list[Prediction]:
    return repo.read_predictions(limit)


def get_metrics() -> Metrics:
    return repo.read_metrics()
