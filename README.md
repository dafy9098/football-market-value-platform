# Value Scout: Football Player Market Value Platform

Value Scout predicts each football player's next Transfermarkt valuation and flags
**Rising** players: those expected to grow faster than their peers. It is a batch
Bronze/Silver/Gold Parquet pipeline, a DuckDB-backed FastAPI service and a Next.js
dashboard, built for the Big Data Analysis course at ITS.

## Architecture

```text
Kaggle CSVs -> Bronze -> Silver -> Gold (Parquet, DuckDB)
                                    |
              features -> HistGradientBoosting -> predictions + Rising flag
                                    |
Dashboard (Next.js) <- HTTP/JSON <- FastAPI: controller -> service -> data access
```

Predictions are computed once in batch and stored; the API only reads finished tables.
EA FC 26 game ratings are matched to players for display and never reach the model.

## Results

The score is skill: how much smaller the log error is than with persistence, the guess
that a value does not change.

| Test | log-MAE model | log-MAE persistence | Skill |
|---|---|---|---|
| Walk-forward 2018 to 2024, mean of 7 years | 0.2399 | 0.2500 | +4.1% (lowest +1.4%) |
| Final test 2025 to 2026 | 0.2105 | 0.2291 | +8.1% |

492 of 41,495 scored players are Rising (1.2%). In the walk-forward backtest, Rising
players grew 21.5% more than their peers, against 20.0% for a simple momentum rule.
Full tables: [`docs/model-comparison`](./docs/model-comparison) (squared error) and
[`docs/model-comparison-mae`](./docs/model-comparison-mae) (absolute error, deployed).

### Spark MLlib cross-check

Mean skill over the 7 walk-forward years, squared-error loss, 6 basic features, Spark in
local mode on one laptop
([`spark_results.csv`](./docs/model-comparison/spark_results.csv)):

| Model | Spark MLlib | scikit-learn |
|---|---|---|
| Linear (Spark) / Ridge (scikit-learn) | -3.9% | -3.9% |
| Random forest | -0.7% | -2.5% |
| Gradient boosting | -1.5% | -1.3% |

The tree settings differ between the two libraries, so the random forest gap does not show
that Spark is more accurate. The deployed model stays in scikit-learn because the data fits
on one machine.

## Known limits

- The final test was seen while choosing the model, so +8.1% may be slightly optimistic.
- Rising measures room to grow against peers. It is not a quality ranking.
- LightGBM and XGBoost score up to 0.5 points higher on the final test.
- The data fits on one machine and the pipeline is batch only. Streaming is not built.
- EA FC 26 ratings cover 65% of Rising players.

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

### Build the data and the model

```powershell
python -m pip install -r data_pipeline\requirements-eval.txt
python data_pipeline\download_kaggle.py --extras
python data_pipeline\build_gold.py --input-dir data\raw --output-dir data
python data_pipeline\build_features_v2.py
python data_pipeline\train_model_v2.py
python data_pipeline\score_players_v2.py
python data_pipeline\build_insights.py
python data_pipeline\build_player_profiles.py
```

EA FC 26 ratings are optional:

```powershell
python data_pipeline\download_kaggle.py --fc26
python data_pipeline\build_fc_ratings.py --fc-csv data\raw\fc26\<file>.csv
```

To repeat the model comparison (slow), run `evaluate_models.py`. `spark_mllib_eval.py` runs
three Spark MLlib models on the same folds; it needs Java 17 and `pip install pyspark`.

Everything under `data\` is ignored by Git. To update the live site, copy the finished
Gold files to `backend\deploy_data\gold\`; see [docs/DEPLOY.md](./docs/DEPLOY.md).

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

### Artifact locations

The API defaults to `data\gold\` and `data\models\`. Override these paths with:

- `FOOTBALL_GOLD_DIR`: directory containing `players.parquet` and `valuations.parquet`
- `FOOTBALL_MODEL_PATH`: trained HistGradientBoosting model file
- `FOOTBALL_METRICS_PATH`: model evaluation JSON file

If a required artifact is missing, the API responds with HTTP 503 rather than
returning fabricated sample data. `player_ratings.parquet` is optional.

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
| `GET` | `/players` | Search, filter, sort and paginate players |
| `GET` | `/players/{id}` | Player details and valuation history |
| `GET` | `/players/{id}/profile` | Club history, recent form, peer rank, EA FC 26 ratings |
| `GET` | `/insights` | Age curve and model evaluation |
| `GET` | `/meta` | Data date and filter options |
| `POST` | `/predict` | Predict a player's next market value |
| `GET` | `/metrics` | Model and persistence-baseline metrics |
| `GET` | `/stream/predictions` | Server-sent events for recent API predictions |

`/predict`, `/metrics` and `/stream/predictions` come from the first version and are not
used by the dashboard.

## Development workflow

The original plan is in [SPRINTS.md](./SPRINTS.md) and [PROGRESS.md](./PROGRESS.md).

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
