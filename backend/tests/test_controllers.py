"""Test LAYER 1 (controller): HTTP endpoints and status codes."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_list_players():
    r = client.get("/players")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 3
    assert len(body["items"]) == 3
    assert body["limit"] == 50
    assert body["offset"] == 0


def test_search_players():
    r = client.get("/players", params={"search": "pemain b"})
    assert [p["id"] for p in r.json()["items"]] == [2]


def test_player_detail_ok():
    r = client.get("/players/1")
    assert r.status_code == 200
    assert "valuations" in r.json()


def test_player_detail_not_found():
    assert client.get("/players/9999").status_code == 404


def test_predict_ok():
    r = client.post("/predict", json={"player_id": 1})
    assert r.status_code == 200
    body = r.json()
    assert body["player_id"] == 1
    assert "is_undervalued" in body


def test_predict_not_found():
    assert client.post("/predict", json={"player_id": 9999}).status_code == 404


def test_predict_validation_error():
    assert client.post("/predict", json={}).status_code == 422


def test_metrics():
    r = client.get("/metrics")
    assert r.status_code == 200
    body = r.json()
    assert body["r2"] == 0.8
    assert body["persistence_baseline"]["mae_log"] == 0.2
    assert body["beats_persistence"] is True


def test_stream_predictions_sse():
    client.post("/predict", json={"player_id": 1})
    with client.stream(
        "GET", "/stream/predictions", params={"max_events": 1, "interval": 0}
    ) as r:
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("text/event-stream")
        assert r.read().decode().startswith("data: ")

def test_players_pagination_params():
    r = client.get("/players", params={"limit": 2, "offset": 2})
    body = r.json()
    assert body["total"] == 3
    assert len(body["items"]) == 1


def test_players_limit_out_of_range_is_rejected():
    assert client.get("/players", params={"limit": 0}).status_code == 422
    assert client.get("/players", params={"limit": 201}).status_code == 422


def test_missing_gold_data_returns_service_unavailable(monkeypatch, tmp_path):
    monkeypatch.setenv("FOOTBALL_GOLD_DIR", str(tmp_path / "missing-gold"))
    response = client.get("/players")
    assert response.status_code == 503
    assert "Gold player table not found" in response.json()["detail"]


def test_missing_model_returns_service_unavailable(monkeypatch, tmp_path):
    monkeypatch.setenv("FOOTBALL_MODEL_PATH", str(tmp_path / "missing-model.joblib"))
    response = client.post("/predict", json={"player_id": 1})
    assert response.status_code == 503
    assert "Trained model not found" in response.json()["detail"]