"""Add point-in-time features to the Gold feature table.

Reads data/gold/features.parquet (from build_gold.py) plus the raw CSVs and writes
data/gold/features_v2.parquet. Every added column is known on the valuation date:

- position, sub_position, height_cm, foot: static player attributes.
- league_id, is_top5: the league recorded on the valuation row itself (NOT the player's
  current league, which would leak the future).
- match statistics (only when appearances.csv exists): totals over the 365 days before the
  valuation date and over the 365 days before that. Per-90 rates need at least 450 minutes.

Contract expiry is deliberately not a feature: players.csv only stores the current contract.
"""

import argparse
from pathlib import Path

import duckdb

TOP5 = ("GB1", "ES1", "L1", "IT1", "FR1")
MIN_MINUTES_FOR_RATE = 450


def _literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _columns(connection: duckdb.DuckDBPyConnection, path: Path) -> set[str]:
    return {
        row[0].lower()
        for row in connection.execute(
            f"DESCRIBE SELECT * FROM read_csv_auto({_literal(str(path))})"
        ).fetchall()
    }


def build_features_v2(raw_dir: Path, gold_dir: Path) -> Path:
    """Write features_v2.parquet (training rows) and scoring_v2.parquet (latest rows)."""
    features = gold_dir / "features.parquet"
    players_csv = raw_dir / "players.csv"
    valuations_csv = raw_dir / "player_valuations.csv"
    for path in (features, players_csv, valuations_csv):
        if not path.is_file():
            raise FileNotFoundError(f"{path} is missing; run build_gold.py first")
    with duckdb.connect(":memory:") as con:
        con.execute(
            f"""
            CREATE VIEW base AS
            SELECT * REPLACE (CAST(valuation_date AS DATE) AS valuation_date,
                              CAST(target_date AS DATE) AS target_date)
            FROM read_parquet({_literal(str(features))})
            """
        )
        output = _write(con, raw_dir, gold_dir, "base", "features_v2.parquet")
        con.execute(
            f"""
            CREATE VIEW base_scoring AS
            WITH v AS (
                SELECT player_id, CAST(date AS DATE) AS valuation_date,
                       CAST(market_value_in_eur AS DOUBLE) AS market_value_eur,
                       lag(CAST(market_value_in_eur AS DOUBLE)) OVER w AS prev_value,
                       lag(CAST(date AS DATE)) OVER w AS prev_date,
                       row_number() OVER (PARTITION BY player_id ORDER BY date DESC) AS rn
                FROM read_csv_auto({_literal(str(valuations_csv))})
                WHERE market_value_in_eur IS NOT NULL AND market_value_in_eur >= 0
                WINDOW w AS (PARTITION BY player_id ORDER BY date)
            )
            SELECT v.player_id, v.valuation_date,
                   date_diff('year', CAST(p.date_of_birth AS DATE), v.valuation_date)
                     - CASE WHEN strftime(v.valuation_date, '%m-%d')
                                 < strftime(CAST(p.date_of_birth AS DATE), '%m-%d')
                            THEN 1 ELSE 0 END AS age,
                   v.market_value_eur,
                   coalesce(v.prev_value, v.market_value_eur) AS previous_market_value_eur,
                   coalesce(date_diff('day', v.prev_date, v.valuation_date), 0)
                     AS days_since_previous_valuation,
                   CAST(NULL AS DOUBLE) AS target_market_value_eur,
                   CAST(NULL AS DATE) AS target_date
            FROM v JOIN read_csv_auto({_literal(str(players_csv))}) p USING (player_id)
            WHERE v.rn = 1 AND p.date_of_birth IS NOT NULL
            """
        )
        _write(con, raw_dir, gold_dir, "base_scoring", "scoring_v2.parquet", check_rows=False)
    return output


def _write(con, raw_dir: Path, gold_dir: Path, base: str, name: str,
           check_rows: bool = True) -> Path:
    players_csv = raw_dir / "players.csv"
    valuations_csv = raw_dir / "player_valuations.csv"
    appearances_csv = raw_dir / "appearances.csv"
    output = gold_dir / name
    player_cols = _columns(con, players_csv)
    valuation_cols = _columns(con, valuations_csv)

    def player_col(name: str, alias: str, default: str = "NULL") -> str:
        return f"{name} AS {alias}" if name in player_cols else f"{default} AS {alias}"

    con.execute(
        f"""
        CREATE OR REPLACE VIEW static AS
        SELECT player_id,
               coalesce(nullif(trim(cast(position AS varchar)), ''), 'Unknown') AS position,
               {player_col("sub_position", "sub_position")},
               {player_col("height_in_cm", "height_cm")},
               {player_col("foot", "foot")}
        FROM read_csv_auto({_literal(str(players_csv))})
        """
    )
    league_expr = (
        "any_value(player_club_domestic_competition_id)"
        if "player_club_domestic_competition_id" in valuation_cols
        else "NULL"
    )
    con.execute(
        f"""
        CREATE OR REPLACE VIEW league AS
        SELECT player_id, CAST(date AS DATE) AS valuation_date,
               {league_expr} AS league_id
        FROM read_csv_auto({_literal(str(valuations_csv))})
        GROUP BY player_id, CAST(date AS DATE)
        """
    )

    stats_select = ""
    stats_join = ""
    if appearances_csv.is_file():
        app_cols = _columns(con, appearances_csv)
        needed = {"player_id", "date", "minutes_played", "goals", "assists"}
        if absent := needed - app_cols:
            raise ValueError(f"appearances.csv is missing columns: {sorted(absent)}")
        yellow = "yellow_cards" if "yellow_cards" in app_cols else "0"
        red = "red_cards" if "red_cards" in app_cols else "0"
        con.execute(
            f"""
            CREATE OR REPLACE VIEW stats AS
            SELECT b.player_id, b.valuation_date,
              count(*) FILTER (WHERE a.date >= b.valuation_date - INTERVAL 365 DAY)
                  AS games_365,
              sum(a.minutes_played) FILTER (
                  WHERE a.date >= b.valuation_date - INTERVAL 365 DAY) AS minutes_365,
              sum(a.goals) FILTER (
                  WHERE a.date >= b.valuation_date - INTERVAL 365 DAY) AS goals_365,
              sum(a.assists) FILTER (
                  WHERE a.date >= b.valuation_date - INTERVAL 365 DAY) AS assists_365,
              sum({yellow}) FILTER (
                  WHERE a.date >= b.valuation_date - INTERVAL 365 DAY) AS yellow_365,
              sum({red}) FILTER (
                  WHERE a.date >= b.valuation_date - INTERVAL 365 DAY) AS red_365,
              sum(a.minutes_played) FILTER (
                  WHERE a.date < b.valuation_date - INTERVAL 365 DAY) AS minutes_prev365,
              sum(a.goals) FILTER (
                  WHERE a.date < b.valuation_date - INTERVAL 365 DAY) AS goals_prev365,
              sum(a.assists) FILTER (
                  WHERE a.date < b.valuation_date - INTERVAL 365 DAY) AS assists_prev365
            FROM {base} b
            JOIN (
                SELECT player_id, CAST(date AS DATE) AS date, minutes_played, goals,
                       assists, {yellow} AS yellow_cards, {red} AS red_cards
                FROM read_csv_auto({_literal(str(appearances_csv))})
            ) a
              ON a.player_id = b.player_id
             AND a.date < b.valuation_date
             AND a.date >= b.valuation_date - INTERVAL 730 DAY
            GROUP BY b.player_id, b.valuation_date
            """
        )
        m = MIN_MINUTES_FOR_RATE
        stats_select = f""",
            s.games_365, s.minutes_365, s.goals_365, s.assists_365,
            s.yellow_365, s.red_365, s.minutes_prev365,
            CASE WHEN s.minutes_365 >= {m} THEN s.goals_365 * 90.0 / s.minutes_365 END
                AS goals_p90_365,
            CASE WHEN s.minutes_365 >= {m} THEN s.assists_365 * 90.0 / s.minutes_365 END
                AS assists_p90_365,
            CASE WHEN s.minutes_prev365 >= {m}
                 THEN s.goals_prev365 * 90.0 / s.minutes_prev365 END AS goals_p90_prev,
            CASE WHEN s.minutes_prev365 >= {m}
                 THEN s.assists_prev365 * 90.0 / s.minutes_prev365 END AS assists_p90_prev"""
        stats_join = (
            "LEFT JOIN stats s ON s.player_id = b.player_id "
            "AND s.valuation_date = b.valuation_date"
        )

    top5 = ", ".join(_literal(code) for code in TOP5)
    query = f"""
        SELECT b.*, st.position, st.sub_position, st.height_cm, st.foot,
               coalesce(l.league_id, 'Unknown') AS league_id,
               CAST(coalesce(l.league_id, '') IN ({top5}) AS INTEGER) AS is_top5
               {stats_select}
        FROM {base} b
        LEFT JOIN static st ON st.player_id = b.player_id
        LEFT JOIN league l ON l.player_id = b.player_id
                          AND l.valuation_date = b.valuation_date
        {stats_join}
    """
    expected = con.execute(f"SELECT count(*) FROM {base}").fetchone()[0]
    con.execute(f"COPY ({query}) TO {_literal(str(output))} (FORMAT PARQUET)")
    written = con.execute(
        f"SELECT count(*) FROM read_parquet({_literal(str(output))})"
    ).fetchone()[0]
    if check_rows and written != expected:
        raise RuntimeError(f"row count changed by joins: {expected} -> {written}")
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--gold-dir", type=Path, default=Path("data/gold"))
    args = parser.parse_args()
    path = build_features_v2(args.raw_dir, args.gold_dir)
    print(f"Wrote {path}")


if __name__ == "__main__":
    main()
