# Football Player Market Value Platform

A football market-value prediction project built around a local Bronze/Silver/Gold
data pipeline, a DuckDB-backed FastAPI service, and a Next.js dashboard.

Project status and outstanding work are tracked in [PROGRESS.md](./PROGRESS.md).
The four-week delivery plan is in [SPRINTS.md](./SPRINTS.md).

## Architecture

```text
Kaggle CSVs
   |
   v
Bronze -> Silver -> Gold Parquet tables
                         |
                         v
Dashboard -> FastAPI -> DuckDB
             HTTP / SSE
```

The batch pipeline prepares Parquet tables and a prediction model. The API reads
the Gold tables and model artifacts; it does not write to the lakehouse. Streaming
with Redpanda and Spark Structured Streaming is planned work, not part of the
current local MVP.

## Prerequisites

- Python 3.11 or newer
- Bun and Node.js 22 for the dashboard

## Setup and run (Windows PowerShell)

Run these commands from the repository root. The first command creates a virtual
environment; activate it again in each new terminal before running Python commands.

```powershell
python -m venv backend\.venv
.\backend\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements-dev.txt
```

### Download data and build model artifacts

The downloader fetches only `players.csv` and `player_valuations.csv` from Kaggle
dataset version 679. It does not download the full archive.

```powershell
python data_pipeline\download_kaggle.py
python data_pipeline\build_gold.py --input-dir data\raw --output-dir data
python data_pipeline\train_model.py --gold-dir data\gold --model-dir data\models
```

This creates Bronze, Silver, and Gold Parquet files, a HistGradientBoosting model,
and `metrics.json` under `data\`. The entire `data\` directory is ignored by Git;
do not force-add the source CSVs or generated artifacts.

The current chronological holdout for dataset version 679 reports log-MAE 0.2357
versus 0.2373 for persistence, and R² 0.9478 versus 0.9335. The generated
`metrics.json` contains the holdout date, per-season errors, and baseline comparison.

### Start the API

In a terminal with the virtual environment activated:

```powershell
Set-Location backend
uvicorn app.main:app --reload
```

The API listens at `http://localhost:8000`; its interactive documentation is at
`http://localhost:8000/docs`.

### Start the dashboard

In a second terminal:

```powershell
Set-Location dashboard
bun install --frozen-lockfile
bun run dev
```

Open `http://localhost:3000`. The dashboard uses the API at
`http://localhost:8000` by default. To use another API URL, set
`NEXT_PUBLIC_API_URL` before starting or building the dashboard.

Selecting a player loads their profile and automatically requests a prediction.
The history chart includes a dated value row for every valuation; hover a chart
point to see its date and value.

### Artifact locations

The API defaults to `data\gold\` and `data\models\`. Override these paths with:

- `FOOTBALL_GOLD_DIR`: directory containing `players.parquet` and `valuations.parquet`
- `FOOTBALL_MODEL_PATH`: trained HistGradientBoosting model file
- `FOOTBALL_METRICS_PATH`: model evaluation JSON file

If a required artifact is missing, the API responds with HTTP 503 rather than
returning fabricated sample data.

## Tests and checks

Backend tests and lint:

```powershell
Set-Location backend
ruff check . ..\data_pipeline
pytest
```

Dashboard checks:

```powershell
Set-Location dashboard
bun install --frozen-lockfile
bun run lint
bun run typecheck
bun run build
```

The backend tests cover data access, business logic, API controllers, and a
small CSV-to-model pipeline integration test. GitHub Actions runs backend and
dashboard checks on pull requests.

## API endpoints

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Health check |
| `GET` | `/players?search=&limit=&offset=` | Search and paginate players |
| `GET` | `/players/{id}` | Player profile and valuation history |
| `POST` | `/predict` | Predict a player's next market value |
| `GET` | `/metrics` | Model and persistence-baseline metrics |
| `GET` | `/stream/predictions` | Server-sent events for recent API predictions |

The SSE endpoint is an application-level slice; the Redpanda/Spark streaming
pipeline is still planned.

## Development workflow

- Keep `main` demo-ready; use short-lived `feat/<topic>` or `fix/<topic>` branches.
- Open a pull request into `main`; wait for CI and a teammate review before merging.
- `backend/app/schemas.py` is the shared API contract. Get code-owner approval
  before making breaking changes; adding optional fields is generally safer.

## Data source and licensing

The source is Kaggle's [Football Data from Transfermarkt](https://www.kaggle.com/datasets/davidcariboo/player-scores),
version 679, listed as CC0: Public Domain. Its upstream project is
[dcaribou/transfermarkt-datasets](https://github.com/dcaribou/transfermarkt-datasets).
The dataset contains material collected from Transfermarkt; do not scrape the
site or commit the raw dataset to this repository. Cite the dataset and discuss
data provenance and legal/ethical considerations in the project report.

The code in this repository is licensed under MIT; see [LICENSE](./LICENSE).
The code license does not apply to the dataset.
