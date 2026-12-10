import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_build_gold_and_train_model(tmp_path):
    input_dir = tmp_path / "raw"
    output_dir = tmp_path / "data"
    input_dir.mkdir()
    (input_dir / "players.csv").write_text(
        "player_id,name,position,date_of_birth,current_club_name,"
        "current_club_domestic_competition_id\n"
        "1,Player One,Attack,2000-01-01,Club One,league_one\n"
        "2,Player Two,Midfield,1999-02-01,Club Two,league_two\n"
        "3,Player Three,Defender,1998-03-01,Club Three,league_one\n",
        encoding="utf-8",
    )
    valuation_rows = ["player_id,date,market_value_in_eur"]
    for player_id, value in ((1, 1_000_000), (2, 2_000_000), (3, 3_000_000)):
        for year, multiplier in ((2022, 1), (2023, 2), (2024, 3)):
            valuation_rows.append(f"{player_id},{year}-06-01,{value * multiplier}")
    (input_dir / "player_valuations.csv").write_text(
        "\n".join(valuation_rows) + "\n", encoding="utf-8"
    )

    subprocess.run(
        [
            sys.executable,
            str(ROOT / "data_pipeline" / "build_gold.py"),
            "--input-dir",
            str(input_dir),
            "--output-dir",
            str(output_dir),
        ],
        check=True,
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "data_pipeline" / "train_model.py"),
            "--gold-dir",
            str(output_dir / "gold"),
            "--model-dir",
            str(output_dir / "models"),
        ],
        check=True,
        cwd=ROOT,
        capture_output=True,
        text=True,
    )

    assert (output_dir / "gold" / "players.parquet").is_file()
    assert (output_dir / "gold" / "valuations.parquet").is_file()
    assert (output_dir / "models" / "hist_gradient_boosting.joblib").is_file()
    metrics = json.loads((output_dir / "models" / "metrics.json").read_text(encoding="utf-8"))
    assert metrics["model_name"] == "hist-gradient-boosting"
    assert metrics["persistence_baseline"]["mae_log"] >= 0
    assert isinstance(metrics["beats_persistence"], bool)
