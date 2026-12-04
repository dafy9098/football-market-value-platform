"""Test LAYER 2 (business logic): rules and calculations."""

import pytest

from app.services import player_service as service


def test_get_player_detail_includes_valuations():
    detail = service.get_player_detail(1)
    assert detail.id == 1
    assert len(detail.valuations) >= 1


def test_get_player_detail_unknown_raises():
    with pytest.raises(service.PlayerNotFoundError):
        service.get_player_detail(9999)


def test_predict_rising_player_is_undervalued():
    # Pemain 1 naik 12 jt -> 20 jt, jadi prediksi di atas nilai terakhir.
    result = service.predict(1)
    assert result.predicted_value_eur > result.last_known_value_eur
    assert result.is_undervalued is True


def test_predict_falling_player_is_not_undervalued():
    result = service.predict(3)
    assert result.predicted_value_eur < result.last_known_value_eur
    assert result.is_undervalued is False


def test_predict_difference_is_consistent():
    result = service.predict(2)
    assert result.difference_eur == result.predicted_value_eur - result.last_known_value_eur


def test_predict_is_stored_in_latest_predictions():
    service.predict(1)
    assert service.latest_predictions(1)[0].player_id == 1

def test_list_players_page_wraps_result():
    page = service.list_players_page(limit=2, offset=0)
    assert page.total == 3
    assert len(page.items) == 2
    assert page.limit == 2
    assert page.offset == 0
    
def test_predict_includes_provenance_fields():
    result = service.predict(1)
    assert result.model_version == service.MODEL_VERSION
    assert result.predicted_at.tzinfo is not None