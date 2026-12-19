# API image: FastAPI + DuckDB reading the small Gold files in deploy_data/.
FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    FOOTBALL_GOLD_DIR=/app/deploy_data/gold \
    FOOTBALL_PREDICTIONS_PATH=/app/deploy_data/gold/predictions.parquet \
    FOOTBALL_MODEL_PATH=/app/deploy_data/models/hist_gradient_boosting.joblib \
    FOOTBALL_METRICS_PATH=/app/deploy_data/models/metrics.json

COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend/app backend/app
COPY deploy_data deploy_data

WORKDIR /app/backend
# Render/Fly/HF set PORT; default 8000 for local runs.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
