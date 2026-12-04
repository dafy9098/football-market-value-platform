# PROGRESS

How to read this: `[x]` means complete **and** the tests are green in CI.
The weekly plan is in `SPRINTS.md`. Numbers in parentheses (W1-W4) indicate the target week.

The actual status can always be checked at:
- API: open `http://localhost:8000/docs` (endpoint list, try it directly)
- Tests: **Actions** tab on GitHub (green = safe, red = broken)

Layer rules: Frontend → Controller → Business logic → Data access → DB.
Do not skip layers.

## Layer 1: Controller (`backend/app/controllers/`)
- [x] `GET /players` (list + search)
- [x] `GET /players/{id}` (profile + valuation history)
- [x] `POST /predict`
- [x] `GET /metrics`
- [x] `GET /stream/predictions` (SSE)

## Layer 2: Business logic (`backend/app/services/`)
- [x] Player list and details
- [x] "Undervalued" rule (15% threshold)
- [ ] Replace placeholder predictions with LightGBM/Ridge models (W3)
- [ ] Add rolling-form features from streaming events (W3)

## Layer 3: Data access (`backend/app/data_access/`)
- [x] Read/write functions using sample data (FAKE)
- [ ] Read the Gold table (Parquet) through DuckDB (W2)
- [ ] Write and read the `predictions` table (W3)

## Contract
- [x] Freeze `backend/app/schemas.py` (W1, day 2)
- [x] Pagination (`PlayerPage`) and prediction provenance (`predicted_at`, `model_version`) added; tagged `contract-v1`

## Frontend (`dashboard/`)
- [ ] Copy dashboard-3 into `dashboard/` and make `bun run build` succeed (W1)
- [ ] Player list and detail pages using the API (W1)
- [ ] Historical value chart (W2)
- [ ] Model metrics page (W2)
- [ ] Prediction stream panel (SSE) and "undervalued" list (W3)

## Data pipeline (outside the application stack, data population only)
- [ ] Docker Compose Redpanda + Spark smoke test (W1)
- [ ] Bronze: Kaggle CSV → Parquet (W1)
- [ ] Silver (W1-W2)
- [ ] Gold: point-in-time feature table (W2)
- [ ] Persistence baseline and Ridge (W1-W2)
- [ ] LightGBM + `metrics.json` (W2)
- [ ] Replay producer → Redpanda (W3)
- [ ] Spark Structured Streaming → latest feature table (W3)
- [ ] Spark vs DuckDB benchmark, 1x and 10x data (W4)

## CI/CD
- [x] Backend CI (ruff + pytest)
- [ ] Dashboard CI (enable the commented block in `ci.yml`) (W1)
- [ ] Branch protection (PR must be green) (W1)
- [ ] Deploy the dashboard to Vercel (W4)

## Report and demo (W4)
- [ ] Data legal/ethical section (Transfermarkt ToS, CC0, no scraping)
- [ ] Honest statement: medium data, streaming = historical replay
- [ ] Crowd-sourced label bias discussion
- [ ] End-to-end demo rehearsal (2 consecutive runs without errors)

## Notes
- The data is still sample data. The dashboard can be built against this API contract
  without waiting for the pipeline.
- Changing `backend/app/schemas.py` changes the contract. Notify the team.
- Features are frozen on Thursday of week 4.
