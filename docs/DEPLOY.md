# Deploying the platform

Two pieces: the **API** (Docker, free host) and the **dashboard** (Vercel).
Deploy the API first, because the dashboard needs its URL.

## What ships

`deploy_data/` holds the small files the API reads (about 6 MB): Gold
`players`, `valuations`, `predictions` and the trained model. They are derived
from the CC0 Kaggle dataset `davidcariboo/player-scores`. Raw CSVs and
`features.parquet` are not shipped.

Refresh it after retraining:

    python data_pipeline/build_gold.py
    python data_pipeline/score_players.py
    copy data/gold/{players,valuations,predictions}.parquet -> deploy_data/gold/
    copy data/models/{hist_gradient_boosting.joblib,metrics.json} -> deploy_data/models/

The model is pickled with scikit-learn 1.8, so `backend/requirements.txt`
pins `scikit-learn>=1.8,<1.9`. Do not loosen it.

## 1. API on Render (free)

1. render.com, New, Blueprint (or Web Service), connect the GitHub repo.
2. Runtime: Docker. Dockerfile path: `Dockerfile` (repo root). Plan: Free.
3. Environment variable `CORS_ORIGINS` = your Vercel URL, for example
   `https://football-dashboard.vercel.app,http://localhost:3000`
   (no trailing slash; comma-separated).
4. Deploy. Check `https://<service>.onrender.com/health` returns `{"status":"ok"}`.

The free plan sleeps after about 15 minutes idle. The first request then takes
30 to 60 seconds. Open `/health` once before a demo.

## 2. Dashboard on Vercel

1. vercel.com, Add New Project, import the same repo.
2. Root Directory: `dashboard`. Framework: Next.js (auto-detected).
3. Environment variable `NEXT_PUBLIC_API_URL` = the Render URL (no trailing slash).
4. Deploy, then put the Vercel URL into `CORS_ORIGINS` on Render and redeploy
   the API.

## Local check (needs Docker)

    docker build -t football-api .
    docker run --rm -p 8000:8000 football-api
    curl localhost:8000/health

## Known limits

- Player photos are hotlinked from Transfermarkt (`image_url`); if the host
  blocks them the UI shows initials.
- "Recent predictions" are served from API memory and reset on every restart.
