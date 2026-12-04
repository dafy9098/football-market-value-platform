# SPRINTS (4 weeks)

Rhythm: 15-minute Monday planning meeting. Friday demo for the Head of IT, then check off items in `PROGRESS.md`.

## v1 stack (minimum)

| Component | Used | Deferred / dropped |
|---|---|---|
| Storage | Parquet + DuckDB | Delta Lake, PostgreSQL, MinIO |
| Batch | PySpark | Airflow/Prefect (Makefile is sufficient) |
| Streaming | Redpanda + Spark Structured Streaming (thin slice) | football-data.org (bonus only) |
| ML | Ridge (baseline) + LightGBM | XGBoost, SHAP |
| Model versioning | Model file + `metrics.json` | MLflow |
| Backend | FastAPI (already available) | backend deployment |
| Dashboard | dashboard-3 + Recharts | - |
| Infrastructure | Docker Compose (Redpanda + Spark) | Kubernetes, paid cloud |
| Deployment | Dashboard to Vercel; local pipeline | - |

## Week 1: Foundation and contracts

- Download the dataset, create Bronze, and begin Silver
- EDA and baseline persistence
- Freeze the `schemas.py` contract on day 2
- Move dashboard-3 into `dashboard/`, connect it to the sample data API, and enable the dashboard CI job
- Everyone: run a Docker Compose smoke test for Redpanda and Spark

**Done when:** backend and dashboard CI are green; player list and detail pages are available from the API; Bronze is populated; `bun run build` succeeds.

## Week 2: Real data and model

- Silver and Gold (point-in-time feature table, time-based split)
- Ridge followed by LightGBM, with metrics in `metrics.json`
- Data access reads Gold through DuckDB
- Historical value chart and metrics page

**Done when:** the dashboard shows real players; R² and MAE outperform the persistence baseline.

## Week 3: Thin streaming and integration

- Replay producer → Redpanda → Spark Streaming → latest feature table
- Integrate the model into business logic
- `/predict` uses the real model; SSE reads the prediction table
- Prediction stream panel and "undervalued" list

**Done when:** one event from the producer visibly changes the prediction on the dashboard end to end.

## Week 4: Polish, report, and demo

- Days 1-3: bug fixes, Spark vs DuckDB benchmark (1x and 10x data only), and dashboard deployment to Vercel
- **Feature freeze on Thursday**
- Final day: report and demo rehearsal

Required report sections: data legal/ethical issues, honest medium-data statement, streaming as historical replay, and crowd-sourced label bias.

**Done when:** the end-to-end demo runs twice consecutively without errors and the report is complete.

## Safety nets

1. **Run the Spark + Redpanda smoke test in week 1.** If it is not working on the team laptops by the end of week 1, use a plain Python consumer with Redpanda for streaming and report this honestly.
2. **If week 2 falls behind,** drop LightGBM first: use Ridge only and document why. The end-to-end flow in week 3 matters more than accuracy.

## Biggest risk

Streaming in week 3 has no room for retries. The week 1 smoke test must not be skipped.
