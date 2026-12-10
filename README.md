# Football Player Market Value Lakehouse

Big data project: batch and streaming ETL plus a football player market value prediction application.
See `PROGRESS.md` for status and `SPRINTS.md` for the four-week plan.

## Application architecture (3 layers)

```
Frontend (dashboard/, Next.js)
   │ HTTP / SSE
Controller     backend/app/controllers/   receive requests, validate, and return JSON
   │
Business logic backend/app/services/      rules and calculations
   │
Data access    backend/app/data_access/   read/write data from Gold Parquet
   │
DB             Parquet (Gold), read through DuckDB
```

The Bronze/Silver/Gold pipeline and streaming only **populate the DB**; the application only **reads** it.

## Running the backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Open http://localhost:8000/docs to view and try all endpoints.

## Building real-data artifacts

Download the two required CSVs from the pinned Kaggle dataset version, then build
the local artifacts (all `data/` contents are ignored by Git):

```bash
python data_pipeline/download_kaggle.py
python data_pipeline/build_gold.py --input-dir data/raw --output-dir data
python data_pipeline/train_model.py --gold-dir data/gold --model-dir data/models
```

The downloader fetches only `players.csv` and `player_valuations.csv` from
[Football Data from Transfermarkt](https://www.kaggle.com/datasets/davidcariboo/player-scores),
version 679 (CC0: Public Domain); the archive and raw data are not added to Git.

The pipeline writes Bronze, Silver, and Gold Parquet tables plus a
HistGradientBoosting model and `metrics.json`. The API reads `data/gold/` and
`data/models/` by default. Override
these locations with `FOOTBALL_GOLD_DIR`, `FOOTBALL_MODEL_PATH`, and
`FOOTBALL_METRICS_PATH` when needed. Missing artifacts return HTTP 503 rather than
serving fabricated sample data.

## Running the dashboard

```bash
cd dashboard
bun install --frozen-lockfile
bun run dev
```

The dashboard defaults to `http://localhost:8000`; set
`NEXT_PUBLIC_API_URL` before building if the API is hosted elsewhere.

## Tests and lint

```bash
cd backend
ruff check . ../data_pipeline
pytest
```

Tests are divided by layer: `tests/test_data_access.py`, `tests/test_services.py`,
`tests/test_controllers.py`, and `tests/test_pipeline.py`.

## Endpoints

| Method | Path | Function |
|---|---|---|
| GET | `/players?search=` | list and search players |
| GET | `/players/{id}` | player profile and valuation history |
| POST | `/predict` | market value prediction (`{"player_id": 1}`) |
| GET | `/metrics` | model metrics |
| GET | `/stream/predictions` | latest prediction stream (SSE) |
| GET | `/health` | health check |

## Workflow

- `main` is always demo-ready. Nobody commits directly to it.
- Work on short-lived branches, one per task: `feat/<topic>` or `fix/<topic>`
  (for example `feat/duckdb-data-access`). Merge within a day or two.
- Open a pull request into `main`. CI (ruff + pytest) must be green and at
  least one teammate must review it.
- `backend/app/schemas.py` is the API contract and is frozen. Changes need
  approval from the code owner (see `.github/CODEOWNERS`). Adding an optional
  field is usually safe. Renaming or removing a field, or changing a type,
  is a breaking change and the whole team must be told first.

## License

Code: MIT (see `LICENSE`). This license covers only the code in this repository and **does not**
cover the data. The data comes from dcaribou/transfermarkt-datasets, and the original content belongs to
Transfermarkt; do not upload the raw data back to the repository.

## Notes

- The raw dataset and generated artifacts are not stored in this repository. Build them locally before using player, prediction, and metrics endpoints.
- Source data: Kaggle's `davidcariboo/player-scores` dataset (CC0). Do not scrape Transfermarkt.
  Include attribution and its non-commercial/academic nature in the report.
