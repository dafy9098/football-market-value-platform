"""Download the Kaggle CSVs used by the local data pipeline.

The two required files always download. With --extras the optional tables used for
extra model features and dashboard charts are fetched too; a missing optional file only
produces a warning. With --fc26 the EA FC 26 ratings dataset (display only, optional) is
downloaded and unzipped into <output-dir>/fc26 as well.
"""

import argparse
import shutil
import zipfile
from pathlib import Path
from urllib.request import Request, urlopen

DATASET = "davidcariboo/player-scores"
DATASET_VERSION = 679
REQUIRED_FILES = ("players.csv", "player_valuations.csv")
OPTIONAL_FILES = ("appearances.csv", "competitions.csv", "clubs.csv", "transfers.csv")
FC26_DATASET = "rovnez/fc-26-fifa-26-player-data"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"
)


def download_file(filename: str, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / filename
    partial = target.with_suffix(target.suffix + ".part")
    url = (
        f"https://www.kaggle.com/api/v1/datasets/download/{DATASET}/{filename}"
        f"?datasetVersionNumber={DATASET_VERSION}"
    )
    request = Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 Chrome/131.0 Safari/537.36"
        },
    )
    try:
        with urlopen(request, timeout=120) as response, partial.open("wb") as output:
            shutil.copyfileobj(response, output, length=1024 * 1024)
        if partial.stat().st_size == 0:
            raise RuntimeError(f"Kaggle returned an empty file for {filename}")
        partial.replace(target)
    finally:
        if partial.exists():
            partial.unlink()
    print(f"Downloaded {filename} ({target.stat().st_size:,} bytes)")
    return target


def extract_csvs(archive: Path, target_dir: Path) -> list[Path]:
    """Unzip every CSV in the archive flat into target_dir and return their paths."""
    target_dir.mkdir(parents=True, exist_ok=True)
    found: list[Path] = []
    with zipfile.ZipFile(archive) as bundle:
        for member in bundle.namelist():
            if member.lower().endswith(".csv"):
                target = target_dir / Path(member).name
                with bundle.open(member) as source, target.open("wb") as output:
                    shutil.copyfileobj(source, output)
                found.append(target)
    return found


def download_fc26(output_dir: Path) -> list[Path]:
    """Download the whole FC 26 dataset (a zip) and unzip its CSV files."""
    target_dir = output_dir / "fc26"
    target_dir.mkdir(parents=True, exist_ok=True)
    archive = target_dir / "fc26.zip"
    url = f"https://www.kaggle.com/api/v1/datasets/download/{FC26_DATASET}"
    request = Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urlopen(request, timeout=300) as response, archive.open("wb") as output:
            shutil.copyfileobj(response, output, length=1024 * 1024)
        csvs = extract_csvs(archive, target_dir)
    finally:
        if archive.exists():
            archive.unlink()
    if not csvs:
        raise RuntimeError("The FC 26 download contained no CSV file")
    for csv in csvs:
        print(f"FC 26 file: {csv} ({csv.stat().st_size:,} bytes)")
    print(
        "Next: python data_pipeline/build_fc_ratings.py --fc-csv "
        f"{csvs[0]}  (pick the player-level file if there are several)"
    )
    return csvs


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("data/raw"))
    parser.add_argument(
        "--extras",
        action="store_true",
        help="also download appearances, competitions, clubs and transfers (optional tables)",
    )
    parser.add_argument(
        "--fc26",
        action="store_true",
        help="also download the EA FC 26 ratings dataset into <output-dir>/fc26 (optional)",
    )
    args = parser.parse_args()
    for filename in REQUIRED_FILES:
        download_file(filename, args.output_dir)
    if args.extras:
        for filename in OPTIONAL_FILES:
            try:
                download_file(filename, args.output_dir)
            except (OSError, RuntimeError) as error:  # optional tables must not stop the run
                print(f"WARNING: could not download {filename}: {error}")
    if args.fc26:
        try:
            download_fc26(args.output_dir)
        except (OSError, RuntimeError, zipfile.BadZipFile) as error:  # display-only, optional
            print(f"WARNING: could not download FC 26 data: {error}")
            print(f"Download it by hand: https://www.kaggle.com/datasets/{FC26_DATASET}")


if __name__ == "__main__":
    main()
