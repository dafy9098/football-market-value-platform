# Pack v3: club history + match output

Unzip at the repo root (overwrites the files listed below).

## Run locally
1. Download the extra raw files if you do not have them yet: `python data_pipeline/download_kaggle.py --extras`
   (needs appearances.csv, clubs.csv, transfers.csv in data/raw).
2. `python data_pipeline/build_player_profiles.py`  -> data/gold/player_seasons.parquet and player_recent.parquet
3. `cd backend && python -m pytest -q`   (expect 49 passed)
4. Restart uvicorn; check http://127.0.0.1:8000/players/418560/profile (any player id)
5. Dashboard: `npm run build` (no new packages)

## Deploy
Copy the two new parquet files into `backend/deploy_data/gold/` next to the others, commit, push.
Without them the endpoint returns 503 and the dashboard simply hides the two cards.

## Limits (shown in the UI help text)
- Fee is only from transfers.csv; free moves and loans both appear as "Free or loan".
- Players with no match records get an empty club history.
- Display only; the model does not use these numbers. No FIFA attributes.
