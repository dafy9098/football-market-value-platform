"""Test LAYER 3 (data access): fungsi baca/tulis memenuhi kontraknya."""

from app.data_access import player_repository as repo


def test_read_players_returns_list():
    assert len(repo.read_players()) >= 1


def test_read_players_search_filters_by_name():
    result = repo.read_players("pemain a")
    assert [p.id for p in result] == [1]


def test_read_player_missing_returns_none():
    assert repo.read_player(9999) is None


def test_read_valuations_sorted_history():
    history = repo.read_valuations(1)
    assert history == sorted(history, key=lambda v: v.date)


def test_read_metrics_has_fields():
    m = repo.read_metrics()
    assert 0 <= m.r2 <= 1
    assert m.error_by_season
