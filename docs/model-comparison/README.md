# Model comparison: how to run it locally

Run from the repo root, in PowerShell. Python 3.11+.

```powershell
pip install -r data_pipeline/requirements-eval.txt
python data_pipeline/download_kaggle.py --extras      # adds appearances, competitions, clubs, transfers
python data_pipeline/build_gold.py                    # rebuilds data/gold (same as before)
python data_pipeline/build_features_v2.py             # adds position, league, match stats
python data_pipeline/evaluate_models.py --quick       # sanity run, minutes
python data_pipeline/evaluate_models.py               # full run
python data_pipeline/spark_mllib_eval.py              # needs Java 17+, optional
```

Send back the whole `docs/model-comparison/` folder (CSV files and `summary.md`).

Protocol: expanding window, retrained per fold; test years 2018-2024; 2025-2026 is a final
test that is never used to choose anything. Skill = 1 - log-MAE / persistence log-MAE.
