"""Contract v4: club history and recent form from data_pipeline/build_player_profiles.py."""

import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
ROOT = Path(__file__).resolve().parents[2]


def _run_script(*args: str) -> None:
    result = subprocess.run(
        [sys.executable, *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8"
    )
    assert result.returncode == 0, f"{args[0]} failed:\n{result.stderr[-1500:]}"


def _make_raw(raw: Path) -> None:
    raw.mkdir()
    apps = []
    for d in pd.date_range("2024-08-01", "2026-05-30", freq="10D"):
        club = 10 if d >= pd.Timestamp("2025-07-01") else 20
        apps.append((1, d.date().isoformat(), club, 90, 1, 1))
    pd.DataFrame(
        apps, columns=["player_id", "date", "player_club_id", "minutes_played", "goals", "assists"]
    ).to_csv(raw / "appearances.csv", index=False)
    pd.DataFrame(
        {
            "player_id": [1, 1],
            "date": ["2024-08-01", "2026-06-12"],
            "market_value_in_eur": [1_000_000, 3_000_000],
        }
    ).to_csv(raw / "player_valuations.csv", index=False)
    pd.DataFrame({"club_id": [10, 20], "name": ["Club Ten", "Club Twenty"]}).to_csv(
        raw / "clubs.csv", index=False
    )
    pd.DataFrame(
        {
            "player_id": [1],
            "transfer_date": ["2025-07-05"],
            "from_club_id": [20],
            "to_club_id": [10],
            "transfer_fee": [1_500_000],
        }
    ).to_csv(raw / "transfers.csv", index=False)


def _build(tmp_path: Path) -> None:
    raw = tmp_path / "raw"
    _make_raw(raw)
    gold = Path(os.environ["FOOTBALL_GOLD_DIR"])
    _run_script(
        "data_pipeline/build_player_profiles.py", "--raw-dir", str(raw), "--gold-dir", str(gold)
    )


def test_profile_is_503_until_the_tables_are_built():
    assert client.get("/players/1/profile").status_code == 503


def test_profile_unknown_player_is_404(tmp_path):
    _build(tmp_path)
    assert client.get("/players/99999/profile").status_code == 404


def test_profile_has_club_history_with_fee_and_recent_form(tmp_path):
    _build(tmp_path)
    body = client.get("/players/1/profile").json()
    seasons = {c["season"]: c for c in body["clubs"]}
    assert [c["season"] for c in body["clubs"]] == sorted(seasons, reverse=True)
    assert seasons["2025/26"]["club"] == "Club Ten"
    assert seasons["2025/26"]["fee_eur"] == 1_500_000
    assert seasons["2024/25"]["club"] == "Club Twenty"
    assert seasons["2024/25"]["fee_eur"] is None
    assert seasons["2025/26"]["goals"] == seasons["2025/26"]["games"]
    recent = body["recent"]
    assert recent["minutes"] >= 450
    assert recent["goals_per_90"] == round(recent["goals"] * 90 / recent["minutes"], 2)


def test_player_without_matches_has_empty_profile(tmp_path):
    _build(tmp_path)
    body = client.get("/players/2/profile").json()
    assert body["clubs"] == []
    assert body["recent"] is None


def test_profile_has_ratings_only_when_the_optional_table_exists(tmp_path):
    _build(tmp_path)
    assert client.get("/players/1/profile").json()["ratings"] is None
    gold = Path(os.environ["FOOTBALL_GOLD_DIR"])
    pd.DataFrame(
        {
            "player_id": [1], "matched_by": ["name+club"], "pace": [90], "shooting": [80],
            "passing": [70], "dribbling": [85], "defending": [40], "physical": [75],
            "overall": [84],
        }
    ).to_parquet(gold / "player_ratings.parquet", index=False)
    ratings = client.get("/players/1/profile").json()["ratings"]
    assert ratings["pace"] == 90 and ratings["matched_by"] == "name+club"


def test_build_fc_ratings_keeps_only_unambiguous_matches(tmp_path):
    raw, gold = tmp_path / "raw2", tmp_path / "gold2"
    raw.mkdir()
    pd.DataFrame(
        {
            "player_id": [1, 2, 3], "name": ["Kylian Mbappé", "Rodrigo", "Rodrigo"],
            "date_of_birth": ["1998-12-20", "1999-03-06", "2001-05-22"],
            "current_club_name": ["Real Madrid CF", "Leeds", "Leeds"],
        }
    ).to_csv(raw / "players.csv", index=False)
    fc = tmp_path / "fc.csv"
    pd.DataFrame(
        {
            "long_name": ["Kylian Mbappé Lottin", "Rodrigo Moreno"],
            "club_name": ["Real Madrid", "Leeds"],
            "age": [27, 25], "pace": [97, 70], "shooting": [90, 80], "passing": [80, 70],
            "dribbling": [92, 75], "defending": [36, 40], "physic": [78, 70], "overall": [91, 80],
            "potential": [94, 80], "skill_moves": [5, 3], "weak_foot": [4, 3],
            "preferred_foot": ["Right", "Left"], "work_rate": ["High/Low", "Medium/Medium"],
            "player_positions": ["ST, LW", "CM"],
            "player_traits": ["Speed Dribbler (AI), Finesse Shot", ""],
            "attacking_finishing": [93, 70], "skill_dribbling": [92, 75],
            "mentality_vision": [80, 70], "power_stamina": [88, 70],
            "goalkeeping_diving": [8, 9],
        }
    ).to_csv(fc, index=False)
    _run_script(
        "data_pipeline/build_fc_ratings.py", "--fc-csv", str(fc),
        "--raw-dir", str(raw), "--gold-dir", str(gold),
    )
    out = pd.read_parquet(gold / "player_ratings.parquet")
    assert out["player_id"].tolist() == [1]  # the two Rodrigos are ambiguous, so unmatched
    row = out.iloc[0]
    assert row["potential"] == 94 and row["skill_moves"] == 5
    assert row["preferred_foot"] == "Right" and row["attr__attacking__finishing"] == 93
    assert "attr__skill__dribbling" in out.columns


def test_profile_shows_play_style_and_attribute_groups(tmp_path):
    _build(tmp_path)
    live = Path(os.environ["FOOTBALL_GOLD_DIR"])
    pd.DataFrame(
        {
            "player_id": [1], "matched_by": ["name+dob"], "pace": [90], "shooting": [80],
            "passing": [70], "dribbling": [85], "defending": [40], "physical": [75],
            "overall": [84], "potential": [90], "skill_moves": [4], "weak_foot": [3],
            "preferred_foot": ["Left"], "work_rate": ["High/Medium"],
            "positions": ["ST, CF"], "traits": ["Finesse Shot, Power Header"],
            "attr__attacking__finishing": [91], "attr__mentality__vision": [70],
            "attr__goalkeeping__diving": [9],
        }
    ).to_parquet(live / "player_ratings.parquet", index=False)
    ratings = client.get("/players/1/profile").json()["ratings"]
    assert ratings["potential"] == 90 and ratings["skill_moves"] == 4
    assert ratings["positions"] == ["ST", "CF"]
    assert ratings["traits"] == ["Finesse Shot", "Power Header"]
    groups = {g["group"]: g["items"] for g in ratings["attributes"]}
    assert groups["Attacking"] == [{"name": "Finishing", "value": 91}]
    assert groups["Mentality"][0]["name"] == "Vision"
    assert "Goalkeeping" not in groups  # shown for goalkeepers only


def test_profile_value_rank_within_the_peer_group(tmp_path):
    _build(tmp_path)
    gold = Path(os.environ["FOOTBALL_GOLD_DIR"])
    players = pd.read_parquet(gold / "players.parquet")
    ids = players.sort_values("latest_market_value_eur", ascending=False)["id"].tolist()
    pd.DataFrame(
        {
            "player_id": ids,
            "predicted_value_eur": 1,
            "excess_growth": 0.0,
            "flag": "Steady",
            "peer_group": "Attack|<=21|T1",
            "peer_size": len(ids),
        }
    ).to_parquet(gold / "predictions.parquet", index=False)
    top = client.get(f"/players/{ids[0]}/profile").json()["value_rank"]
    assert top["rank"] == 1 and top["peer_size"] == len(ids)
    assert top["top_percent"] == -(-100 // len(ids))
    bottom = client.get(f"/players/{ids[-1]}/profile").json()["value_rank"]
    assert bottom["rank"] == len(ids) and bottom["top_percent"] == 100
