"""Contract v2: optional profile fields and batch predictions (flag, excess growth)."""

import os
import subprocess
import sys
from pathlib import Path

import duckdb
import pandas as pd
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
ROOT = Path(__file__).resolve().parents[2]


def _gold_dir() -> Path:
    return Path(os.environ["FOOTBALL_GOLD_DIR"])


def _write_predictions() -> None:
    frame = pd.DataFrame(
        {
            "player_id": [1, 2],
            "predicted_value_eur": [25_000_000, 7_000_000],
            "excess_growth": [0.21, -0.05],
            "flag": ["Rising", "Steady"],
        }
    )
    frame.to_parquet(_gold_dir() / "predictions.parquet", index=False)


def test_fields_are_null_without_predictions_table_or_profile_columns():
    player = client.get("/players/1").json()
    for field in ("flag", "predicted_value_eur", "excess_growth", "image_url", "height_cm"):
        assert player[field] is None


def test_players_list_joins_batch_predictions():
    _write_predictions()
    items = {p["id"]: p for p in client.get("/players").json()["items"]}
    assert items[1]["flag"] == "Rising"
    assert items[1]["predicted_value_eur"] == 25_000_000
    assert items[2]["flag"] == "Steady"
    assert items[3]["flag"] is None  # not in the predictions table


def test_predict_takes_flag_from_batch_table():
    _write_predictions()
    body = client.post("/predict", json={"player_id": 2}).json()
    assert body["flag"] == "Steady"
    assert body["is_undervalued"] is False
    assert body["excess_growth"] == -0.05


def test_predict_falls_back_to_simple_rule_without_table():
    body = client.post("/predict", json={"player_id": 1}).json()
    assert body["flag"] == "Rising"
    assert body["excess_growth"] is None


def test_profile_columns_are_returned_when_present():
    path = _gold_dir() / "players.parquet"
    with duckdb.connect(":memory:") as connection:
        connection.execute(f"CREATE TABLE p AS SELECT * FROM read_parquet('{path}')")
        connection.execute("ALTER TABLE p ADD COLUMN image_url VARCHAR")
        connection.execute("ALTER TABLE p ADD COLUMN height_cm INTEGER")
        connection.execute("ALTER TABLE p ADD COLUMN contract_expires DATE")
        connection.execute(
            "UPDATE p SET image_url = 'https://example.test/1.jpg', height_cm = 181,"
            " contract_expires = DATE '2028-06-30' WHERE id = 1"
        )
        connection.execute(f"COPY p TO '{path}' (FORMAT PARQUET)")
    player = client.get("/players/1").json()
    assert player["image_url"] == "https://example.test/1.jpg"
    assert player["height_cm"] == 181
    assert player["contract_expires"] == "2028-06-30"
    assert player["foot"] is None


def test_score_players_writes_predictions_table(tmp_path):
    out_dir = tmp_path / "gold_copy"
    out_dir.mkdir()
    for name in ("players.parquet", "valuations.parquet"):
        (out_dir / name).write_bytes((_gold_dir() / name).read_bytes())
    model_path = Path(os.environ["FOOTBALL_MODEL_PATH"])
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "data_pipeline" / "score_players.py"),
            "--gold-dir",
            str(out_dir),
            "--model-dir",
            str(model_path.parent),
        ],
        check=True,
        cwd=ROOT,
        capture_output=True,
    )
    result = pd.read_parquet(out_dir / "predictions.parquet")
    assert sorted(result["player_id"]) == [1, 2, 3]
    assert set(result["flag"]) <= {"Rising", "Steady"}
    assert result["model_version"].iloc[0] == "hist-gradient-boosting"


def test_build_gold_carries_profile_columns(tmp_path):
    raw, out = tmp_path / "raw", tmp_path / "data"
    raw.mkdir()
    (raw / "players.csv").write_text(
        "player_id,name,position,date_of_birth,image_url,height_in_cm,foot,"
        "country_of_citizenship,sub_position,contract_expiration_date,"
        "highest_market_value_in_eur\n"
        "1,Player One,Attack,2000-01-01,https://example.test/1.jpg,181.0,left,Spain,"
        "Right Winger,2028-06-30,5000000\n",
        encoding="utf-8",
    )
    (raw / "player_valuations.csv").write_text(
        "player_id,date,market_value_in_eur\n1,2023-06-01,1000000\n1,2024-06-01,2000000\n",
        encoding="utf-8",
    )
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "data_pipeline" / "build_gold.py"),
            "--input-dir",
            str(raw),
            "--output-dir",
            str(out),
        ],
        check=True,
        cwd=ROOT,
        capture_output=True,
    )
    row = (
        duckdb.connect(":memory:")
        .execute(
            "SELECT image_url, height_cm, foot, citizenship, sub_position,"
            " contract_expires, peak_value_eur FROM read_parquet(?)",
            [str(out / "gold" / "players.parquet")],
        )
        .fetchone()
    )
    assert row[0] == "https://example.test/1.jpg"
    assert row[1:4] == (181, "left", "Spain")
    assert row[4] == "Right Winger"
    assert str(row[5]) == "2028-06-30"
    assert row[6] == 5_000_000


# ---- contract v3: filters, sorting, /meta and /insights -------------------------------------


def _write_v3_predictions() -> None:
    frame = pd.DataFrame(
        {
            "player_id": [1, 2, 3],
            "as_of_date": pd.to_datetime(["2026-06-01", "2026-06-01", "2026-05-01"]),
            "last_value_eur": [20_000_000, 8_000_000, 3_000_000],
            "predicted_value_eur": [25_000_000, 7_000_000, 2_800_000],
            "excess_growth": [0.21, -0.05, -0.02],
            "flag": ["Rising", "Steady", "Steady"],
            "peer_group": ["Attack | <=21 | top5", "Midfield | 26-29 | other", "Defender | 30+"],
            "peer_size": [40, 120, 90],
            "model_version": ["hgb-mae-extra-v2"] * 3,
        }
    )
    frame.to_parquet(_gold_dir() / "predictions.parquet", index=False)


def test_players_filter_by_flag_position_age_and_sort():
    _write_v3_predictions()
    rising = client.get("/players", params={"flag": "Rising"}).json()
    assert [p["id"] for p in rising["items"]] == [1]
    assert rising["total"] == 1
    assert rising["items"][0]["peer_group"] == "Attack | <=21 | top5"
    assert rising["items"][0]["peer_size"] == 40

    midfield = client.get("/players", params={"position": "midfield"}).json()
    assert [p["id"] for p in midfield["items"]] == [2]

    older = client.get("/players", params={"age_min": 26}).json()
    assert {p["id"] for p in older["items"]} == {2, 3}

    by_excess = client.get("/players", params={"sort": "excess"}).json()
    assert [p["id"] for p in by_excess["items"]] == [1, 3, 2]

    by_age = client.get("/players", params={"sort": "age"}).json()
    assert [p["id"] for p in by_age["items"]] == [1, 2, 3]


def test_flag_filter_without_predictions_returns_nothing_not_an_error():
    response = client.get("/players", params={"flag": "Rising"})
    assert response.status_code == 200
    assert response.json()["total"] == 0


def test_players_rejects_unknown_sort_and_flag():
    assert client.get("/players", params={"sort": "nonsense"}).status_code == 422
    assert client.get("/players", params={"flag": "Maybe"}).status_code == 422


def test_meta_reports_counts_and_freshness():
    _write_v3_predictions()
    meta = client.get("/meta").json()
    assert meta["players_total"] == 3
    assert meta["players_scored"] == 3
    assert meta["rising_total"] == 1
    assert meta["data_as_of"] == "2025-06-01"
    assert meta["model_version"] == "hgb-mae-extra-v2"


def test_meta_without_predictions():
    meta = client.get("/meta").json()
    assert meta["players_scored"] == 0
    assert meta["rising_total"] == 0


def test_insights_missing_is_503_and_present_is_served(tmp_path, monkeypatch):
    monkeypatch.setenv("FOOTBALL_INSIGHTS_PATH", str(tmp_path / "nope.json"))
    assert client.get("/insights").status_code == 503
    path = tmp_path / "insights.json"
    path.write_text('{"age_curve": {}}', encoding="utf-8")
    monkeypatch.setenv("FOOTBALL_INSIGHTS_PATH", str(path))
    assert client.get("/insights").json() == {"age_curve": {}}
