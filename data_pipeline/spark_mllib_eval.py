"""Spark MLlib counterpart of evaluate_models.py (same folds, same target).

Runs LinearRegression, RandomForestRegressor and GBTRegressor on the walk-forward folds and
writes docs/model-comparison/spark_results.csv. Needs Java 17 and `pip install pyspark`.
Spark is not required by the data size (the whole table fits in memory); it is here so the
course's distributed-processing requirement has a measured comparison, not an assumption.

Usage:  python data_pipeline/spark_mllib_eval.py [--quick]
"""

import argparse
import time
from pathlib import Path

WALK_YEARS = list(range(2018, 2025))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gold-dir", type=Path, default=Path("data/gold"))
    parser.add_argument("--out-dir", type=Path, default=Path("docs/model-comparison"))
    parser.add_argument("--quick", action="store_true", help="10%% of rows, fewer trees")
    args = parser.parse_args()

    from pyspark.ml import Pipeline
    from pyspark.ml.evaluation import RegressionEvaluator
    from pyspark.ml.feature import VectorAssembler
    from pyspark.ml.regression import (
        GBTRegressor,
        LinearRegression,
        RandomForestRegressor,
    )
    from pyspark.sql import SparkSession
    from pyspark.sql import functions as F

    spark = (SparkSession.builder.master("local[*]").appName("football-eval")
             .config("spark.driver.memory", "4g").config("spark.sql.shuffle.partitions", "8")
             .getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    df = spark.read.parquet(str(args.gold_dir / "features.parquet")).filter(
        (F.col("age").isNotNull()) & (F.col("market_value_eur") >= 0)
        & (F.col("previous_market_value_eur") >= 0)
        & (F.col("days_since_previous_valuation") >= 0)
        & (F.col("target_market_value_eur") >= 0))
    df = (df.withColumn("target_date", F.to_date("target_date"))
          .withColumn("log_value", F.log1p("market_value_eur"))
          .withColumn("log_change", F.col("log_value") - F.log1p("previous_market_value_eur"))
          .withColumn("log_days", F.log1p("days_since_previous_valuation"))
          .withColumn("age_x_change", F.col("age") * F.col("log_change"))
          .withColumn("value_x_change", F.col("log_value") * F.col("log_change"))
          .withColumn("label", F.log1p("target_market_value_eur") - F.col("log_value")))
    if args.quick:
        df = df.sample(fraction=0.1, seed=42)
    df = df.cache()
    columns = ["age", "log_value", "log_change", "log_days", "age_x_change", "value_x_change"]
    assembler = VectorAssembler(inputCols=columns, outputCol="features", handleInvalid="skip")
    trees = 20 if args.quick else 60
    learners = {
        "spark_linear": LinearRegression(featuresCol="features", labelCol="label"),
        "spark_random_forest": RandomForestRegressor(
            featuresCol="features", labelCol="label", numTrees=trees, maxDepth=8,
            subsamplingRate=0.3, seed=42),
        "spark_gbt": GBTRegressor(featuresCol="features", labelCol="label",
                                  maxIter=40 if args.quick else 100, maxDepth=5, seed=42),
    }
    mae = RegressionEvaluator(labelCol="label", predictionCol="prediction", metricName="mae")
    r2 = RegressionEvaluator(labelCol="label", predictionCol="prediction", metricName="r2")
    rows = []
    folds = [(str(y), f"{y}-01-01", f"{y + 1}-01-01") for y in WALK_YEARS]
    folds.append(("final_2025_2026", "2025-01-01", "2100-01-01"))
    for fold, start, end in folds:
        train = df.filter(F.col("target_date") < F.lit(start).cast("date"))
        test = df.filter((F.col("target_date") >= F.lit(start).cast("date"))
                         & (F.col("target_date") < F.lit(end).cast("date")))
        n_test = test.count()
        if n_test < 100:
            continue
        persistence = test.select(F.avg(F.abs("label"))).first()[0]
        rows.append({"fold": fold, "model": "persistence", "log_mae": persistence,
                     "skill_vs_persistence": 0.0, "r2_log_change": None, "seconds": 0,
                     "n_test": n_test})
        for name, learner in learners.items():
            started = time.time()
            fitted = Pipeline(stages=[assembler, learner]).fit(train)
            predicted = fitted.transform(test)
            value = mae.evaluate(predicted)
            rows.append({"fold": fold, "model": name, "log_mae": value,
                         "skill_vs_persistence": 1 - value / persistence,
                         "r2_log_change": r2.evaluate(predicted),
                         "seconds": round(time.time() - started, 1), "n_test": n_test})
            print(f"fold {fold} {name:<20} MAE {value:.4f} skill {1 - value / persistence:+.3f}")
    import pandas as pd

    args.out_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(args.out_dir / "spark_results.csv", index=False)
    print(f"Wrote {args.out_dir / 'spark_results.csv'}")
    spark.stop()


if __name__ == "__main__":
    main()
