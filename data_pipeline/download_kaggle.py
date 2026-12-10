"""Download only the player and valuation CSVs used by the local data pipeline."""

import argparse
import shutil
from pathlib import Path
from urllib.request import Request, urlopen

DATASET = "davidcariboo/player-scores"
DATASET_VERSION = 679
REQUIRED_FILES = ("players.csv", "player_valuations.csv")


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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("data/raw"))
    args = parser.parse_args()
    for filename in REQUIRED_FILES:
        download_file(filename, args.output_dir)


if __name__ == "__main__":
    main()
