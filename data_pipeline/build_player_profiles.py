"""Build the club-history and recent-form tables shown on the player page.

Inputs (data/raw): appearances.csv and player_valuations.csv are required; clubs.csv and
transfers.csv are used when present (club names, transfer fees).

Outputs (data/gold):
  player_seasons.parquet  one row per player, club and season (seasons run July to June):
                          games, minutes, goals, assists, the valuation closest to season end,
                          and the transfer fee into that club that season when one is recorded
  player_recent.parquet   totals over the 365 days before the latest valuation date

Display only: nothing here feeds the model, so there is no leakage risk.
"""

import argparse
from pathlib import Path

import duckdb

SEASON_START = "(year(a.date) - CASE WHEN month(a.date) < 7 THEN 1 ELSE 0 END)"


def _literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _columns(con: duckdb.DuckDBPyConnection, path: Path) -> set[str]:
    rows = con.execute(f"DESCRIBE SELECT * FROM read_csv_auto({_literal(str(path))})").fetchall()
    return {r[0] for r in rows}


def build_player_profiles(raw_dir: Path, gold_dir: Path) -> tuple[Path, Path]:
    appearances = raw_dir / "appearances.csv"
    valuations = raw_dir / "player_valuations.csv"
    clubs = raw_dir / "clubs.csv"
    transfers = raw_dir / "transfers.csv"
    for required in (appearances, valuations):
        if not required.is_file():
            raise FileNotFoundError(
                f"{required} not found; run data_pipeline/download_kaggle.py --extras"
            )
    gold_dir.mkdir(parents=True, exist_ok=True)
    seasons_out = gold_dir / "player_seasons.parquet"
    recent_out = gold_dir / "player_recent.parquet"

    with duckdb.connect(":memory:") as con:
        app_cols = _columns(con, appearances)
        needed = {"player_id", "date", "minutes_played", "goals", "assists", "player_club_id"}
        absent = needed - app_cols
        if absent:
            raise ValueError(f"appearances.csv is missing columns: {sorted(absent)}")

        con.execute(
            f"""
            CREATE TABLE app AS
            SELECT player_id, CAST(date AS DATE) AS date, player_club_id AS club_id,
                   COALESCE(minutes_played, 0) AS minutes,
                   COALESCE(goals, 0) AS goals, COALESCE(assists, 0) AS assists
            FROM read_csv_auto({_literal(str(appearances))})
            WHERE date IS NOT NULL
            """
        )
        con.execute(
            f"""
            CREATE TABLE val AS
            SELECT player_id, CAST(date AS DATE) AS date, market_value_in_eur AS value
            FROM read_csv_auto({_literal(str(valuations))})
            WHERE market_value_in_eur IS NOT NULL
            """
        )
        as_of = con.execute("SELECT max(date) FROM val").fetchone()[0]

        if clubs.is_file() and {"club_id", "name"} <= _columns(con, clubs):
            con.execute(
                "CREATE TABLE club AS SELECT club_id, name "
                f"FROM read_csv_auto({_literal(str(clubs))})"
            )
        else:
            con.execute(
                "CREATE TABLE club AS SELECT NULL::BIGINT AS club_id, NULL::VARCHAR AS name "
                "WHERE false"
            )

        has_transfers = transfers.is_file() and {
            "player_id", "transfer_date", "to_club_id", "transfer_fee",
        } <= _columns(con, transfers)
        if has_transfers:
            con.execute(
                f"""
                CREATE TABLE fee AS
                SELECT player_id, to_club_id AS club_id,
                       year(CAST(transfer_date AS DATE))
                         - CASE WHEN month(CAST(transfer_date AS DATE)) < 7
                                THEN 1 ELSE 0 END AS season_start,
                       max(transfer_fee) AS fee,
                       count(*) AS n
                FROM read_csv_auto({_literal(str(transfers))})
                WHERE transfer_date IS NOT NULL
                GROUP BY ALL
                """
            )
        else:
            con.execute(
                "CREATE TABLE fee AS SELECT NULL::BIGINT AS player_id, NULL::BIGINT AS club_id, "
                "NULL::INTEGER AS season_start, NULL::DOUBLE AS fee, NULL::BIGINT AS n WHERE false"
            )

        con.execute(
            f"""
            CREATE TABLE stint AS
            SELECT a.player_id, a.club_id, {SEASON_START} AS season_start,
                   count(*) AS games, sum(a.minutes) AS minutes,
                   sum(a.goals) AS goals, sum(a.assists) AS assists
            FROM app a
            GROUP BY ALL
            """
        )
        # valuation closest to the end of each season (30 June)
        con.execute(
            """
            CREATE TABLE stint_value AS
            SELECT s.player_id, s.club_id, s.season_start,
                   arg_min(
                       v.value,
                       abs(date_diff('day', v.date, make_date(s.season_start + 1, 6, 30)))
                   ) AS value
            FROM stint s JOIN val v ON v.player_id = s.player_id
            GROUP BY ALL
            """
        )
        con.execute(
            f"""
            COPY (
                SELECT s.player_id,
                       printf('%d/%02d', s.season_start, (s.season_start + 1) % 100) AS season,
                       s.season_start,
                       s.club_id,
                       COALESCE(c.name, 'Club ' || CAST(s.club_id AS VARCHAR)) AS club,
                       CAST(sv.value AS BIGINT) AS value_eur,
                       CASE WHEN f.fee > 0 THEN CAST(f.fee AS BIGINT) END AS fee_eur,
                       CASE WHEN f.n IS NULL THEN NULL
                            WHEN f.fee > 0 THEN NULL
                            WHEN f.fee = 0 THEN 'Free or loan'
                            ELSE 'Undisclosed' END AS fee_note,
                       CAST(s.games AS INTEGER) AS games,
                       CAST(s.minutes AS INTEGER) AS minutes,
                       CAST(s.goals AS INTEGER) AS goals,
                       CAST(s.assists AS INTEGER) AS assists
                FROM stint s
                LEFT JOIN stint_value sv USING (player_id, club_id, season_start)
                LEFT JOIN club c ON c.club_id = s.club_id
                LEFT JOIN fee f ON f.player_id = s.player_id AND f.club_id = s.club_id
                                AND f.season_start = s.season_start
                ORDER BY s.player_id, s.season_start DESC
            ) TO {_literal(str(seasons_out))} (FORMAT PARQUET)
            """
        )
        con.execute(
            f"""
            COPY (
                SELECT player_id,
                       CAST(count(*) AS INTEGER) AS games,
                       CAST(sum(minutes) AS INTEGER) AS minutes,
                       CAST(sum(goals) AS INTEGER) AS goals,
                       CAST(sum(assists) AS INTEGER) AS assists,
                       DATE {_literal(str(as_of))} AS as_of
                FROM app
                WHERE date > DATE {_literal(str(as_of))} - INTERVAL 365 DAY
                  AND date <= DATE {_literal(str(as_of))}
                GROUP BY player_id
            ) TO {_literal(str(recent_out))} (FORMAT PARQUET)
            """
        )
        n_seasons = con.execute(
            f"SELECT count(*) FROM read_parquet({_literal(str(seasons_out))})"
        ).fetchone()[0]
        n_recent = con.execute(
            f"SELECT count(*) FROM read_parquet({_literal(str(recent_out))})"
        ).fetchone()[0]
    print(f"{seasons_out}: {n_seasons:,} rows, {recent_out}: {n_recent:,} players, as of {as_of}")
    return seasons_out, recent_out


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--gold-dir", type=Path, default=Path("data/gold"))
    args = parser.parse_args()
    build_player_profiles(args.raw_dir, args.gold_dir)


if __name__ == "__main__":
    main()
