"""Smoke tests for the v2 feature builder and the walk-forward evaluation (synthetic data)."""

import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def _make_raw(raw: Path) -> None:
    rng = np.random.default_rng(0)
    players, valuations, apps = [], [], []
    for pid in range(1, 61):
        dob = pd.Timestamp("1995-01-01") + pd.Timedelta(days=int(rng.integers(0, 3000)))
        players.append((pid, f"P{pid}", "Attack", "Centre-Forward", 180, "right",
                        dob.strftime("%Y-%m-%d"), "C", "GB1"))
        date, value = pd.Timestamp("2014-06-01"), 1_000_000.0
        while date < pd.Timestamp("2026-06-01"):
            value = max(50_000.0, value * float(np.exp(rng.normal(0.02, 0.2))))
            valuations.append((pid, date.strftime("%Y-%m-%d"), int(value), "GB1"))
            date += pd.Timedelta(days=180)
        for k in range(40):
            apps.append((pid, (pd.Timestamp("2013-09-01") + pd.Timedelta(days=90 * k))
                         .strftime("%Y-%m-%d"), 90, 1, 0, 0, 0))
    pd.DataFrame(players, columns=["player_id", "name", "position", "sub_position",
                                   "height_in_cm", "foot", "date_of_birth",
                                   "current_club_name",
                                   "current_club_domestic_competition_id"]
                 ).to_csv(raw / "players.csv", index=False)
    pd.DataFrame(valuations, columns=["player_id", "date", "market_value_in_eur",
                                      "player_club_domestic_competition_id"]
                 ).to_csv(raw / "player_valuations.csv", index=False)
    pd.DataFrame(apps, columns=["player_id", "date", "minutes_played", "goals", "assists",
                                "yellow_cards", "red_cards"]
                 ).to_csv(raw / "appearances.csv", index=False)


def _run(*args: str) -> None:
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True, capture_output=True)


def test_features_v2_keep_rows_and_have_no_future_leak(tmp_path):
    raw, data = tmp_path / "raw", tmp_path / "data"
    raw.mkdir()
    _make_raw(raw)
    _run("data_pipeline/build_gold.py", "--input-dir", str(raw), "--output-dir", str(data))
    _run("data_pipeline/build_features_v2.py", "--raw-dir", str(raw),
         "--gold-dir", str(data / "gold"))
    base = pd.read_parquet(data / "gold" / "features.parquet")
    v2 = pd.read_parquet(data / "gold" / "features_v2.parquet")
    assert len(v2) == len(base)
    assert {"position", "is_top5", "minutes_365", "goals_p90_365"} <= set(v2.columns)
    # Appearances are every 90 days with 90 minutes: a 365-day window holds 4 or 5 games,
    # never more, so any larger count would mean future matches were counted.
    assert v2["games_365"].dropna().max() <= 5


def test_walk_forward_runs_and_writes_outputs(tmp_path):
    raw, data, out = tmp_path / "raw", tmp_path / "data", tmp_path / "out"
    raw.mkdir()
    _make_raw(raw)
    _run("data_pipeline/build_gold.py", "--input-dir", str(raw), "--output-dir", str(data))
    _run("data_pipeline/build_features_v2.py", "--raw-dir", str(raw),
         "--gold-dir", str(data / "gold"))
    _run("data_pipeline/evaluate_models.py", "--gold-dir", str(data / "gold"),
         "--out-dir", str(out), "--models", "hgb,hgb+extra,ridge", "--bootstrap", "20")
    results = pd.read_csv(out / "results.csv")
    assert {"persistence", "hgb", "hgb+extra", "ridge"} <= set(results["model"])
    assert "final_2025_2026" in set(results["fold"])
    assert (out / "summary.md").is_file()
    # Training rows must end before each test year: guaranteed by construction, and the
    # skill of persistence against itself is exactly zero.
    persistence = results[results["model"] == "persistence"]
    assert (persistence["skill_vs_persistence"].abs() < 1e-12).all()


def test_v2_train_and_score_write_predictions_with_contract_columns(tmp_path):
    raw, data = tmp_path / "raw", tmp_path / "data"
    raw.mkdir()
    _make_raw(raw)
    _run("data_pipeline/build_gold.py", "--input-dir", str(raw), "--output-dir", str(data))
    _run("data_pipeline/build_features_v2.py", "--raw-dir", str(raw),
         "--gold-dir", str(data / "gold"))
    _run("data_pipeline/train_model_v2.py", "--gold-dir", str(data / "gold"),
         "--model-dir", str(data / "models"))
    _run("data_pipeline/score_players_v2.py", "--gold-dir", str(data / "gold"),
         "--model-dir", str(data / "models"))
    predictions = pd.read_parquet(data / "gold" / "predictions.parquet")
    assert {"player_id", "as_of_date", "last_value_eur", "predicted_value_eur",
            "excess_growth", "flag", "peer_group", "peer_size",
            "model_version"} <= set(predictions.columns)
    assert len(predictions) == 60
    assert predictions["player_id"].is_unique
    assert predictions["model_version"].iloc[0] == "hgb-mae-extra-v2"
    assert set(predictions["flag"]) <= {"Rising", "Steady"}


def test_build_insights_writes_age_curve_and_skips_missing_model_results(tmp_path):
    import json

    raw, data = tmp_path / "raw", tmp_path / "data"
    raw.mkdir()
    _make_raw(raw)
    _run("data_pipeline/build_gold.py", "--input-dir", str(raw), "--output-dir", str(data))
    _run("data_pipeline/build_features_v2.py", "--raw-dir", str(raw),
         "--gold-dir", str(data / "gold"))
    _run("data_pipeline/build_insights.py", "--gold-dir", str(data / "gold"),
         "--docs-dir", str(tmp_path / "no-docs"))
    insights = json.loads((data / "gold" / "insights.json").read_text(encoding="utf-8"))
    assert insights["model"] is None
    assert insights["data_as_of"].startswith("2026")
    assert set(insights["age_curve"]) == {"All", "Attack", "Midfield", "Defender", "Goalkeeper"}
    for row in insights["age_curve"]["All"]:
        assert row["p25"] <= row["p50"] <= row["p75"]
        assert row["n"] >= 30
