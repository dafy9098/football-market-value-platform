# Pack v3b: Skill Profile radar (EA FC 26 ratings) via surrogate key

Apply AFTER pack-v3 (it overwrites some of the same backend files with newer versions).

1. Download the Kaggle CSV (rovnez/fc-26-fifa-26-player-data) and note its path.
2. `python data_pipeline/build_fc_ratings.py --fc-csv path\to\file.csv`
   It prints which columns it used, the match rate, and the match rate among Rising players.
   If it says the columns are not recognised, send me the printed column list.
3. `cd backend && python -m pytest -q` (expect 51 passed), restart uvicorn, `npm run build` in dashboard.
4. Deploy: copy data/gold/player_ratings.parquet to backend/deploy_data/gold/.

Matching: normalised name (full, first+last, first two words, initial+last) plus date of birth, club, or age (within 1 year).
A link is kept only when the key is unique on both sides; ambiguous players get no radar.
Without the parquet file the card is simply hidden.
