# Deploying on Vercel (two projects, one repo)

The API and the dashboard are separate Vercel projects that import the same
GitHub repo. Deploy the API first; the dashboard needs its URL.

## What ships

`backend/deploy_data/` holds the small files the API reads (about 6 MB): Gold
`players`, `valuations`, `predictions`, and the trained model. They come from
the CC0 Kaggle dataset `davidcariboo/player-scores`. The API uses
`<repo>/data` when it exists (local work) and falls back to
`backend/deploy_data` when it does not (deployed bundle).

Refresh after retraining:

    python data_pipeline/build_gold.py
    python data_pipeline/score_players.py
    copy data/gold/{players,valuations,predictions}.parquet -> backend/deploy_data/gold/
    copy data/models/{hist_gradient_boosting.joblib,metrics.json} -> backend/deploy_data/models/

The model is pickled with scikit-learn 1.8; `requirements.txt` pins
`scikit-learn>=1.8,<1.9`. Do not loosen it.

## 1. API project

1. vercel.com, Add New, Project, import the repo.
2. Root Directory: `backend`. Framework preset: FastAPI or Other.
3. Environment variable `CORS_ORIGINS` = `http://localhost:3000` for now.
4. Deploy. Check `https://<api>.vercel.app/health` returns `{"status":"ok"}`
   and `/players?limit=1` returns a player.

## 2. Dashboard project

1. Add New, Project, import the same repo again.
2. Root Directory: `dashboard`.
3. Environment variable `NEXT_PUBLIC_API_URL` = the API URL (no trailing slash).
4. Deploy, then set `CORS_ORIGINS` on the API project to the dashboard URL
   (comma-separate several) and redeploy the API.

## Known limits

- Serverless: the "Recent predictions" list lives in memory per instance, so it
  is not reliable and may be empty. The live stream reconnects when a
  function invocation ends.
- The first request after idle can take a few seconds (cold start).
- Player photos are hotlinked from Transfermarkt; blocked images show initials.
