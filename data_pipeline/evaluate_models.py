"""Walk-forward model comparison for next-valuation prediction.

Target: log change to the NEXT valuation, y = log1p(next_value) - log1p(current_value).
Persistence ("value stays the same") predicts y = 0, so log-MAE of the value equals the
mean absolute error of y.

Protocol (expanding window, retrained from scratch for every fold):
  fold Y (Y = 2018..2024): train on rows whose target_date < Y-01-01, test on target_date in Y.
  final test: train on target_date < 2025-01-01, test on target_date >= 2025-01-01. These years
  are NOT used to choose anything; read them last.

Metrics per fold: log-MAE, skill score vs persistence (1 - MAE / MAE_persistence), R2 on the
log change y. Rising rules are compared on the same folds (see rising_rules).

Usage (from the repo root):
  python data_pipeline/evaluate_models.py --quick            # about 5 minutes, sanity run
  python data_pipeline/evaluate_models.py                    # full run
Outputs go to docs/model-comparison/.
"""

import argparse
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

BASE_FEATURES = [
    "age", "log_value", "log_change", "log_days", "age_x_change", "value_x_change",
]
STATIC_FEATURES = ["position_code", "sub_position_code", "height_cm", "foot_code",
                   "league_code", "is_top5"]
STAT_FEATURES = [
    "games_365", "minutes_365", "goals_365", "assists_365", "yellow_365", "red_365",
    "minutes_prev365", "goals_p90_365", "assists_p90_365", "goals_p90_prev",
    "assists_p90_prev", "goals_p90_delta", "assists_p90_delta",
]
STAT_COUNT_COLUMNS = ["games_365", "minutes_365", "goals_365", "assists_365",
                      "yellow_365", "red_365", "minutes_prev365"]
APPEARANCES_START = pd.Timestamp("2013-07-01")  # before this the table has no coverage
WALK_YEARS = list(range(2018, 2025))
FINAL_START = pd.Timestamp("2025-01-01")
AGE_BANDS = [-1, 21, 25, 29, 200]


CATEGORICAL = (("position", "position_code"), ("sub_position", "sub_position_code"),
               ("foot", "foot_code"), ("league_id", "league_code"))


def add_features(df: pd.DataFrame, categories: dict[str, list] | None = None
                 ) -> tuple[pd.DataFrame, list[str], dict[str, list]]:
    """Derive model features. Pass `categories` from training when scoring new rows, so the
    integer codes of position, foot and league mean the same thing at train and score time."""
    df = df.copy()
    df["valuation_date"] = pd.to_datetime(df["valuation_date"])
    df["log_value"] = np.log1p(df["market_value_eur"].astype(float))
    df["log_change"] = df["log_value"] - np.log1p(df["previous_market_value_eur"].astype(float))
    df["log_days"] = np.log1p(df["days_since_previous_valuation"].astype(float))
    df["age_x_change"] = df["age"] * df["log_change"]
    df["value_x_change"] = df["log_value"] * df["log_change"]

    extra: list[str] = []
    categories = dict(categories or {})
    for column, code in CATEGORICAL:
        if column in df.columns:
            known = categories.get(column)
            if known is None:
                known = sorted(df[column].dropna().astype(str).unique())
                categories[column] = known
            codes = pd.Categorical(df[column].astype(str).where(df[column].notna()),
                                   categories=known).codes
            df[code] = pd.Series(codes, index=df.index).replace(-1, np.nan)
            extra.append(code)
    for column in ("height_cm", "is_top5"):
        if column in df.columns:
            extra.append(column)
    if "minutes_365" in df.columns:
        covered = df["valuation_date"] >= APPEARANCES_START
        for column in STAT_COUNT_COLUMNS:
            df[column] = df[column].where(~covered | df[column].notna(), 0.0)
        df["goals_p90_delta"] = df["goals_p90_365"] - df["goals_p90_prev"]
        df["assists_p90_delta"] = df["assists_p90_365"] - df["assists_p90_prev"]
        extra += [c for c in STAT_FEATURES if c in df.columns]
    df["age_band"] = pd.cut(df["age"], AGE_BANDS, labels=False)
    df["peer"] = (df["position"].astype(str) + "|" + df["age_band"].astype(str)
                  if "position" in df.columns else df["age_band"].astype(str))
    return df, extra, categories


def load_frame(gold_dir: Path) -> tuple[pd.DataFrame, list[str]]:
    """Return the modelling frame and the list of extra (v2) feature names present."""
    path = gold_dir / "features_v2.parquet"
    if not path.is_file():
        print(f"NOTE: {path} not found, using features.parquet (base features only)")
        path = gold_dir / "features.parquet"
    df = pd.read_parquet(path)
    df["target_date"] = pd.to_datetime(df["target_date"])
    df = df[
        df["age"].notna()
        & (df["market_value_eur"] >= 0)
        & (df["previous_market_value_eur"] >= 0)
        & (df["days_since_previous_valuation"] >= 0)
        & (df["target_market_value_eur"] >= 0)
    ]
    df, extra, _ = add_features(df)
    df["y"] = np.log1p(df["target_market_value_eur"].astype(float)) - df["log_value"]
    return df.sort_values("target_date").reset_index(drop=True), extra


def make_models(
    seed: int, quick: bool
) -> dict[str, tuple[callable, int | None, bool]]:
    """name -> (factory, max_train_rows, uses_extra_features)."""
    cap_slow = 40_000 if quick else 150_000
    num = lambda model: make_pipeline(
        SimpleImputer(strategy="median"), StandardScaler(), model
    )
    registry: dict[str, tuple[callable, int | None, bool]] = {}
    for suffix, extra in (("", False), ("+extra", True)):
        registry[f"hgb{suffix}"] = (
            lambda: HistGradientBoostingRegressor(
                max_iter=150, max_leaf_nodes=31, l2_regularization=10.0,
                early_stopping=True, random_state=seed),
            None, extra)
        registry[f"ridge{suffix}"] = (lambda: num(Ridge(alpha=1.0)), None, extra)
        registry[f"random_forest{suffix}"] = (
            lambda: make_pipeline(
                SimpleImputer(strategy="median"),
                RandomForestRegressor(n_estimators=100 if not quick else 40, min_samples_leaf=20,
                                      n_jobs=-1, random_state=seed)),
            cap_slow, extra)
        registry[f"mlp{suffix}"] = (
            lambda: num(MLPRegressor(hidden_layer_sizes=(64, 32), early_stopping=True,
                                     max_iter=60, random_state=seed)),
            cap_slow, extra)
    # Absolute-error objectives: the score is MAE, and "value stays the same" is exactly right
    # for ~31% of rows, so a squared-error model that nudges those rows loses on MAE.
    registry["hgb_mae+extra"] = (
        lambda: HistGradientBoostingRegressor(
            loss="absolute_error", max_iter=300, max_leaf_nodes=31, l2_regularization=10.0,
            early_stopping=True, random_state=seed),
        None, True)
    try:
        import xgboost as xgb

        registry["xgboost_mae+extra"] = (
            lambda: xgb.XGBRegressor(objective="reg:absoluteerror", n_estimators=400,
                                     max_depth=6, learning_rate=0.05, subsample=0.8,
                                     colsample_bytree=0.8, n_jobs=-1, tree_method="hist",
                                     random_state=seed),
            None, True)

        for suffix, extra in (("", False), ("+extra", True)):
            registry[f"xgboost{suffix}"] = (
                lambda: xgb.XGBRegressor(n_estimators=300, max_depth=6, learning_rate=0.05,
                                         subsample=0.8, colsample_bytree=0.8, n_jobs=-1,
                                         tree_method="hist", random_state=seed),
                None, extra)
    except ImportError:
        print("WARNING: xgboost not installed, skipping")
    try:
        import lightgbm as lgb

        registry["lightgbm_mae+extra"] = (
            lambda: lgb.LGBMRegressor(objective="l1", n_estimators=400, learning_rate=0.05,
                                      num_leaves=31, subsample=0.8, subsample_freq=1,
                                      colsample_bytree=0.8, verbose=-1, random_state=seed),
            None, True)

        for suffix, extra in (("", False), ("+extra", True)):
            registry[f"lightgbm{suffix}"] = (
                lambda: lgb.LGBMRegressor(n_estimators=300, learning_rate=0.05, num_leaves=31,
                                          subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
                                          verbose=-1, random_state=seed),
                None, extra)
    except ImportError:
        print("WARNING: lightgbm not installed, skipping")
    return registry


def folds(df: pd.DataFrame) -> list[tuple[str, pd.Series, pd.Series]]:
    out = []
    for year in WALK_YEARS:
        start, end = pd.Timestamp(f"{year}-01-01"), pd.Timestamp(f"{year + 1}-01-01")
        out.append((str(year), df["target_date"] < start,
                    (df["target_date"] >= start) & (df["target_date"] < end)))
    out.append(("final_2025_2026", df["target_date"] < FINAL_START,
                df["target_date"] >= FINAL_START))
    return out


def score(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    mae = float(mean_absolute_error(y_true, y_pred))
    persistence = float(np.mean(np.abs(y_true)))
    return {
        "log_mae": mae,
        "persistence_log_mae": persistence,
        "skill_vs_persistence": 1.0 - mae / persistence if persistence else float("nan"),
        "r2_log_change": float(r2_score(y_true, y_pred)),
    }


def rising_rules(test: pd.DataFrame, prediction: np.ndarray, top_share: float = 0.15,
                 min_value: float = 500_000.0) -> list[dict[str, float | str]]:
    """Compare three ways to pick 'Rising' players inside one test fold.

    model: top share of predicted log change; age_only: youngest players first (ties broken
    by value); momentum: top share of the previous log change. All use the same eligibility
    (current value >= min_value) and the same number of picks. 'excess' subtracts the median
    actual change of the pick's peer group (position x age band), so a rule that only picks
    young players gets no credit for youth.
    """
    eligible = test[test["market_value_eur"] >= min_value].copy()
    eligible["pred"] = prediction[test.index.get_indexer(eligible.index)]
    peer_median = eligible.groupby("peer")["y"].transform("median")
    eligible["excess_actual"] = eligible["y"] - peer_median
    n_pick = max(1, int(len(eligible) * top_share))
    scores = {
        "model": eligible["pred"],
        "age_only": -eligible["age"] + 1e-9 * eligible["log_value"],
        "momentum": eligible["log_change"],
    }
    rows = []
    for name, series in scores.items():
        picked = eligible.loc[series.nlargest(n_pick).index]
        rows.append({
            "rule": name, "n_picked": n_pick, "n_eligible": len(eligible),
            "mean_actual_change": float(picked["y"].mean()),
            "share_rose": float((picked["y"] > 0).mean()),
            "share_fell": float((picked["y"] < 0).mean()),
            "mean_excess_vs_peers": float(picked["excess_actual"].mean()),
        })
    rows.append({
        "rule": "everyone_eligible", "n_picked": len(eligible), "n_eligible": len(eligible),
        "mean_actual_change": float(eligible["y"].mean()),
        "share_rose": float((eligible["y"] > 0).mean()),
        "share_fell": float((eligible["y"] < 0).mean()),
        "mean_excess_vs_peers": 0.0,
    })
    return rows


def player_bootstrap(test: pd.DataFrame, prediction: np.ndarray, reps: int, seed: int
                     ) -> tuple[float, float]:
    """95% interval of the skill score, resampling whole players (not rows)."""
    frame = pd.DataFrame({
        "player_id": test["player_id"].to_numpy(),
        "model": np.abs(test["y"].to_numpy() - prediction),
        "persistence": np.abs(test["y"].to_numpy()),
    }).groupby("player_id").agg(["sum", "count"])
    model_sum = frame[("model", "sum")].to_numpy()
    base_sum = frame[("persistence", "sum")].to_numpy()
    counts = frame[("model", "count")].to_numpy()
    rng = np.random.default_rng(seed)
    n = len(counts)
    skills = np.empty(reps)
    for i in range(reps):
        pick = rng.integers(0, n, n)
        skills[i] = 1.0 - model_sum[pick].sum() / base_sum[pick].sum()
    del counts
    return float(np.percentile(skills, 2.5)), float(np.percentile(skills, 97.5))


def run(args: argparse.Namespace) -> None:
    warnings.filterwarnings("ignore")
    df, extra = load_frame(args.gold_dir)
    if args.quick:
        keep = df["player_id"].drop_duplicates().sample(frac=0.2, random_state=args.seed)
        df = df[df["player_id"].isin(keep)].reset_index(drop=True)
    print(f"{len(df):,} rows, {df['player_id'].nunique():,} players; extra features: {extra}")
    registry = make_models(args.seed, args.quick)
    wanted = set(args.models.split(",")) if args.models else None
    results, rising, boot = [], [], []
    started = time.time()
    for fold_name, train_mask, test_mask in folds(df):
        train_all, test = df[train_mask], df[test_mask]
        if len(train_all) < 1000 or len(test) < 100:
            print(f"fold {fold_name}: too few rows, skipped")
            continue
        persistence_row = {"fold": fold_name, "model": "persistence", "n_train": len(train_all),
                           "n_test": len(test), **score(test["y"].to_numpy(),
                                                       np.zeros(len(test)))}
        results.append(persistence_row)
        rising += [{"fold": fold_name, "model": "persistence", **r} for r in
                   rising_rules(test, np.zeros(len(test)))]
        for name, (factory, cap, use_extra) in registry.items():
            if wanted and name not in wanted:
                continue
            columns = BASE_FEATURES + (extra if use_extra else [])
            if use_extra and not extra:
                continue
            train = train_all
            if cap and len(train) > cap:
                train = train.sample(cap, random_state=args.seed)
            t0 = time.time()
            model = factory()
            model.fit(train[columns].astype(float), train["y"])
            pred = model.predict(test[columns].astype(float))
            row = {"fold": fold_name, "model": name, "n_train": len(train),
                   "n_test": len(test), "seconds": round(time.time() - t0, 1),
                   **score(test["y"].to_numpy(), pred)}
            results.append(row)
            rising += [{"fold": fold_name, "model": name, **r}
                       for r in rising_rules(test, pred)]
            if name in args.bootstrap_models.split(",") and fold_name.startswith("final"):
                low, high = player_bootstrap(test, pred, args.bootstrap, args.seed)
                boot.append({"fold": fold_name, "model": name, "skill_ci_low": low,
                             "skill_ci_high": high})
            print(f"[{time.time() - started:6.0f}s] fold {fold_name} {name:<18} "
                  f"MAE {row['log_mae']:.4f} skill {row['skill_vs_persistence']:+.3f}")
    write_outputs(args.out_dir, pd.DataFrame(results), pd.DataFrame(rising), pd.DataFrame(boot))


def _md(frame: pd.DataFrame, index: bool = True) -> str:
    try:
        return frame.to_markdown(index=index)
    except ImportError:  # old or missing 'tabulate': fall back to plain text
        return frame.to_string(index=index)


def write_outputs(out_dir: Path, results: pd.DataFrame, rising: pd.DataFrame,
                  boot: pd.DataFrame) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    results.to_csv(out_dir / "results.csv", index=False)
    rising.to_csv(out_dir / "rising_rules.csv", index=False)
    if len(boot):
        boot.to_csv(out_dir / "bootstrap.csv", index=False)
    walk = results[~results["fold"].str.startswith("final")]
    summary = (walk.groupby("model")
               .agg(folds=("fold", "count"), mean_log_mae=("log_mae", "mean"),
                    std_log_mae=("log_mae", "std"),
                    mean_skill=("skill_vs_persistence", "mean"),
                    worst_skill=("skill_vs_persistence", "min"),
                    mean_r2_log_change=("r2_log_change", "mean"))
               .sort_values("mean_skill", ascending=False))
    summary.to_csv(out_dir / "summary_walk_forward.csv")
    final = results[results["fold"].str.startswith("final")].set_index("model")[
        ["log_mae", "skill_vs_persistence", "r2_log_change"]]
    final.to_csv(out_dir / "final_test_2025_2026.csv")
    rising_walk = rising[~rising["fold"].str.startswith("final")]
    rising_summary = (rising_walk[rising_walk["model"].isin(["persistence", "hgb", "hgb+extra"])]
                      .groupby(["model", "rule"])
                      .agg(mean_actual_change=("mean_actual_change", "mean"),
                           share_rose=("share_rose", "mean"),
                           share_fell=("share_fell", "mean"),
                           mean_excess_vs_peers=("mean_excess_vs_peers", "mean")))
    rising_summary.to_csv(out_dir / "rising_summary.csv")
    lines = ["# Model comparison (walk-forward 2018-2024, expanding window)", "",
             "Skill = 1 - log-MAE / persistence log-MAE (0 = no better than 'value stays').", "",
             _md(summary.round(4)), "",
             "## Final test 2025-2026 (read last, never used to choose)", "",
             _md(final.round(4)), "",
             "## Rising rules (walk-forward mean; model column = which predictor ranked)", "",
             _md(rising_summary.round(4))]
    if len(boot):
        lines += ["", "## Player-cluster bootstrap on the final test", "",
                  _md(boot.round(4), index=False)]
    (out_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        pivot = walk.pivot(index="fold", columns="model", values="skill_vs_persistence")
        top = summary.head(6).index
        ax = pivot[top].plot(marker="o", figsize=(9, 4.5))
        ax.axhline(0, color="black", linewidth=0.8)
        ax.set_ylabel("Skill vs persistence")
        ax.set_title("Walk-forward skill by test year")
        plt.tight_layout()
        plt.savefig(out_dir / "skill_by_year.png", dpi=150)
    except ImportError:
        print("matplotlib not installed, chart skipped")
    print(f"Done. Results in {out_dir.resolve()}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--gold-dir", type=Path, default=Path("data/gold"))
    parser.add_argument("--out-dir", type=Path, default=Path("docs/model-comparison"))
    parser.add_argument("--quick", action="store_true", help="20%% of players, smaller models")
    parser.add_argument("--models", default="", help="comma list, e.g. hgb,hgb+extra")
    parser.add_argument("--bootstrap", type=int, default=1000)
    parser.add_argument("--bootstrap-models", default="hgb,hgb+extra,hgb_mae+extra")
    parser.add_argument("--seed", type=int, default=42)
    run(parser.parse_args())


if __name__ == "__main__":
    main()
