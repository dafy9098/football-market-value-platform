"""LAYER 2: BUSINESS LOGIC.

Aturan dan perhitungan ada di sini. Hanya memanggil layer data access.
Tidak boleh tahu soal HTTP (itu urusan controller).
"""

from app.data_access import player_repository as repo
from app.schemas import Metrics, Player, PlayerDetail, Prediction

# Pemain dianggap "undervalued" bila prediksi >= 15% di atas nilai terakhir.
UNDERVALUED_THRESHOLD = 0.15


class PlayerNotFoundError(Exception):
    pass


def list_players(search: str | None = None) -> list[Player]:
    return repo.read_players(search)


def get_player_detail(player_id: int) -> PlayerDetail:
    player = repo.read_player(player_id)
    if player is None:
        raise PlayerNotFoundError(player_id)
    return PlayerDetail(**player.model_dump(), valuations=repo.read_valuations(player_id))


def _predict_value(player: Player) -> int:
    """PLACEHOLDER model: tren valuasi terakhir diteruskan satu langkah.

    Ganti dengan pemanggilan model dari MLflow saat model siap.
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
    )
    repo.write_prediction(result)
    return result


def latest_predictions(limit: int = 20) -> list[Prediction]:
    return repo.read_predictions(limit)


def get_metrics() -> Metrics:
    return repo.read_metrics()
