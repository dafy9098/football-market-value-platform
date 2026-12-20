# PROGRESS

How to read this: `[x]` means complete **and** the tests are green in CI.
The weekly plan is in `SPRINTS.md`. Numbers in parentheses (W1-W4) indicate the target week.

The actual status can always be checked at:
- API: open `http://localhost:8000/docs` (endpoint list, try it directly)
- Tests: **Actions** tab on GitHub (green = safe, red = broken)

## Sprint status (2026-12-11)

**Week 2 is current.** Any unchecked Week 1 item is carryover, not a future Week 1 task.

- Week 1 carryovers: Redpanda/Spark smoke test and branch protection; dashboard CI needs its first successful run.
- Week 2 focus: validate Gold/DuckDB and the HistGradientBoosting comparison, finish dashboard integration, and get CI green.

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
- [ ] Load HistGradientBoosting predictions from the trained model artifact (W2; real-data API and browser prediction pass locally, CI pending)
- [ ] Add rolling-form features from streaming events (W3)

## Layer 3: Data access (`backend/app/data_access/`)
- [ ] Read Gold Parquet tables through DuckDB (W2; live API verified against Kaggle data, CI pending)
- [ ] Write and read the `predictions` table (W3)

## Contract
- [x] Freeze `backend/app/schemas.py` (W1, day 2)
- [x] Pagination (`PlayerPage`) and prediction provenance (`predicted_at`, `model_version`) added; tagged `contract-v1`

## Frontend (`dashboard/`)
- [ ] Player list, detail, dated valuation history, automatic prediction, and metrics page (W1-W2; local browser/build checks pass, CI pending)
- [ ] Prediction stream panel (SSE) and "undervalued" list (W3)

## Data pipeline (outside the application stack, data population only)
- [ ] Docker Compose Redpanda + Spark smoke test (W1)
- [x] Download Kaggle v679 CSVs and build Bronze/Silver/Gold locally (data ignored by Git) (W1-W2)
- [ ] HistGradientBoosting vs persistence acceptance (local holdout passes: MAE 0.2357 vs 0.2373; R² 0.9478 vs 0.9335; CI pending) (W1-W2)
- [ ] LightGBM (deferred; HistGradientBoosting writes `metrics.json`) (W2)
- [ ] Replay producer → Redpanda (W3)
- [ ] Spark Structured Streaming → latest feature table (W3)
- [ ] Spark vs DuckDB benchmark, 1x and 10x data (W4)

## CI/CD
- [x] Backend CI (ruff + pytest)
- [ ] Dashboard CI (enabled; needs successful run) (W1)
- [ ] Branch protection (PR must be green) (W1)
- [ ] Deploy the dashboard to Vercel (W4)

## Report and demo (W4)
- [ ] Data legal/ethical section (Transfermarkt ToS, CC0, no scraping)
- [ ] Honest statement: medium data, streaming = historical replay
- [ ] Crowd-sourced label bias discussion
- [ ] End-to-end demo rehearsal (2 consecutive runs without errors)

## Notes
- Source CSVs and generated model/data artifacts are ignored by Git and must not be committed.
- Kaggle v679 data and the trained model run locally; the backend serves 41,495 players.
- Local browser demo verified the player profile/history, prediction action, and passing model-vs-persistence metrics.
- Dashboard polish: full-width history chart, pill-style player navigation, league filter for the loaded roster, aligned/explained validation metrics, player-stats placeholder (no stats data connected), and an emphasized, clearly separated prediction value/change; local browser, lint, and TypeScript checks pass.
- Accuracy results above use a chronological holdout; remote CI has not yet run on these changes.
- The dashboard can be built against the frozen API contract before local data is generated.
- Changing `backend/app/schemas.py` changes the contract. Notify the team.
- Features are frozen on Thursday of week 4.
