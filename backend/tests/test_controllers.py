"""Test LAYER 1 (controller): endpoint HTTP dan kode status."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_list_players():
    r = client.get("/players")
    assert r.status_code == 200
    assert len(r.json()) >= 1


def test_search_players():
    r = client.get("/players", params={"search": "pemain b"})
    assert [p["id"] for p in r.json()] == [2]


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
    assert "r2" in r.json()


def test_stream_predictions_sse():
    client.post("/predict", json={"player_id": 1})
    with client.stream(
        "GET", "/stream/predictions", params={"max_events": 1, "interval": 0}
    ) as r:
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("text/event-stream")
        assert r.read().decode().startswith("data: ")
