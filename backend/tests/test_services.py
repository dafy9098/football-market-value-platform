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


def test_predict_uses_loaded_model_and_undervalued_rule():
    result = service.predict(1)
    assert result.predicted_value_eur == 30_000_000
    assert result.is_undervalued is True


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
    assert result.model_version == "hist-gradient-boosting"
    assert result.predicted_at.tzinfo is not None