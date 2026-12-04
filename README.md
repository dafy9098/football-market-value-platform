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
Data access    backend/app/data_access/   read/write data (currently sample data)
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

## Tests and lint

```bash
cd backend
ruff check .
pytest
```

Tests are divided by layer: `tests/test_data_access.py`, `tests/test_services.py`,
`tests/test_controllers.py`.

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

- Predictions and data are currently placeholders so the dashboard can be built first.
- Source data: dcaribou/transfermarkt-datasets (CC0). Do not scrape Transfermarkt.
  Include attribution and its non-commercial/academic nature in the report.
