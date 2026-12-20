"""Build Bronze, Silver, and Gold Parquet tables from Transfermarkt CSV exports."""

import argparse
from pathlib import Path

import duckdb


def _literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _copy_parquet(connection: duckdb.DuckDBPyConnection, query: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    connection.execute(f"COPY ({query}) TO {_literal(str(path))} (FORMAT PARQUET)")


def _columns(connection: duckdb.DuckDBPyConnection, path: Path) -> set[str]:
    return {
        row[0].lower()
        for row in connection.execute(
            f"DESCRIBE SELECT * FROM read_csv_auto({_literal(str(path))})"
        ).fetchall()
    }


def build_gold(input_dir: Path, output_dir: Path) -> None:
    players_csv = input_dir / "players.csv"
    valuations_csv = input_dir / "player_valuations.csv"
    missing = [path for path in (players_csv, valuations_csv) if not path.is_file()]
    if missing:
        raise FileNotFoundError(
            "Required Transfermarkt CSV files are missing: "
            + ", ".join(str(path) for path in missing)
        )

    with duckdb.connect(":memory:") as connection:
        player_columns = _columns(connection, players_csv)
        valuation_columns = _columns(connection, valuations_csv)
        required_players = {"player_id", "name", "position", "date_of_birth"}
        required_valuations = {"player_id", "date", "market_value_in_eur"}
        if absent := required_players - player_columns:
            raise ValueError(f"players.csv is missing columns: {', '.join(sorted(absent))}")
        if absent := required_valuations - valuation_columns:
            raise ValueError(
                f"player_valuations.csv is missing columns: {', '.join(sorted(absent))}"
            )

        players_source = (
            f"read_csv_auto({_literal(str(players_csv))})"
        )
        valuations_source = (
            f"read_csv_auto({_literal(str(valuations_csv))})"
        )
        _copy_parquet(
            connection,
            f"SELECT * FROM {players_source}",
            output_dir / "bronze" / "players.parquet",
        )
        _copy_parquet(
            connection,
            f"SELECT * FROM {valuations_source}",
            output_dir / "bronze" / "player_valuations.parquet",
        )

        club_expression = (
            "coalesce(nullif(trim(cast(current_club_name as varchar)), ''), 'Unknown')"
            if "current_club_name" in player_columns
            else "'Unknown'"
        )
        league_expression = (
            "coalesce(nullif(trim(cast("
            "current_club_domestic_competition_id as varchar)), ''), 'Unknown')"
            if "current_club_domestic_competition_id" in player_columns
            else "'Unknown'"
        )
        def optional(column: str, expression: str) -> str:
            return expression if column in player_columns else "NULL"

        profile_expressions = {
            "image_url": optional(
                "image_url", "nullif(trim(cast(image_url AS varchar)), '')"
            ),
            "height_cm": optional("height_in_cm", "try_cast(height_in_cm AS INTEGER)"),
            "foot": optional("foot", "nullif(trim(cast(foot AS varchar)), '')"),
            "citizenship": optional(
                "country_of_citizenship",
                "nullif(trim(cast(country_of_citizenship AS varchar)), '')",
            ),
            "sub_position": optional(
                "sub_position", "nullif(trim(cast(sub_position AS varchar)), '')"
            ),
            "contract_expires": optional(
                "contract_expiration_date", "try_cast(contract_expiration_date AS DATE)"
            ),
            "peak_value_eur": optional(
                "highest_market_value_in_eur",
                "try_cast(highest_market_value_in_eur AS BIGINT)",
            ),
        }
        profile_select = ",\n                ".join(
            f"{expression} AS {name}" for name, expression in profile_expressions.items()
        )
        profile_names = ", ".join(profile_expressions)
        profile_ranked = ", ".join(f"p.{name}" for name in profile_expressions)
        connection.execute(
            f"""
            CREATE TEMP VIEW silver_players AS
            SELECT
                try_cast(player_id AS BIGINT) AS id,
                nullif(trim(cast(name AS varchar)), '') AS name,
                coalesce(nullif(trim(cast(position AS varchar)), ''), 'Unknown') AS position,
                {club_expression} AS club,
                {league_expression} AS league,
                try_cast(date_of_birth AS DATE) AS date_of_birth,
                {profile_select}
            FROM {players_source}
            WHERE try_cast(player_id AS BIGINT) IS NOT NULL
              AND nullif(trim(cast(name AS varchar)), '') IS NOT NULL
              AND try_cast(date_of_birth AS DATE) IS NOT NULL
            """
        )
        connection.execute(
            f"""
            CREATE TEMP VIEW silver_valuations AS
            SELECT
                try_cast(player_id AS BIGINT) AS player_id,
                try_cast(date AS DATE) AS date,
                try_cast(market_value_in_eur AS BIGINT) AS market_value_eur
            FROM {valuations_source}
            WHERE try_cast(player_id AS BIGINT) IS NOT NULL
              AND try_cast(date AS DATE) IS NOT NULL
              AND try_cast(market_value_in_eur AS BIGINT) >= 0
            """
        )
        _copy_parquet(
            connection,
            "SELECT id, name, position, club, league, date_of_birth FROM silver_players",
            output_dir / "silver" / "players.parquet",
        )
        _copy_parquet(
            connection,
            "SELECT player_id, date, market_value_eur FROM silver_valuations",
            output_dir / "silver" / "valuations.parquet",
        )

        _copy_parquet(
            connection,
            f"""
            WITH ranked AS (
                SELECT
                    p.id, p.name, p.position, p.club, p.league, p.date_of_birth,
                    {profile_ranked},
                    v.market_value_eur, v.date,
                    row_number() OVER (PARTITION BY p.id ORDER BY v.date DESC) AS rank
                FROM silver_players p
                JOIN silver_valuations v ON p.id = v.player_id
            )
            SELECT
                id, name, position, club, league,
                date_diff('year', date_of_birth, date)
                    - CASE WHEN strftime(date, '%m-%d') < strftime(date_of_birth, '%m-%d')
                           THEN 1 ELSE 0 END AS age,
                market_value_eur AS latest_market_value_eur,
                {profile_names}
            FROM ranked
            WHERE rank = 1
            """,
            output_dir / "gold" / "players.parquet",
        )
        _copy_parquet(
            connection,
            "SELECT player_id, date, market_value_eur FROM silver_valuations",
            output_dir / "gold" / "valuations.parquet",
        )
        _copy_parquet(
            connection,
            """
            WITH history AS (
                SELECT
                    v.player_id, v.date AS valuation_date, v.market_value_eur,
                    p.date_of_birth,
                    lag(v.market_value_eur, 1, v.market_value_eur) OVER (
                        PARTITION BY v.player_id ORDER BY v.date
                    ) AS previous_market_value_eur,
                    lead(v.market_value_eur) OVER (
                        PARTITION BY v.player_id ORDER BY v.date
                    ) AS target_market_value_eur,
                    lead(v.date) OVER (
                        PARTITION BY v.player_id ORDER BY v.date
                    ) AS target_date,
                    lag(v.date) OVER (
                        PARTITION BY v.player_id ORDER BY v.date
                    ) AS previous_date
                FROM silver_valuations v
                JOIN silver_players p ON p.id = v.player_id
            )
            SELECT
                player_id, valuation_date,
                date_diff('year', date_of_birth, valuation_date)
                    - CASE WHEN strftime(valuation_date, '%m-%d') < strftime(date_of_birth, '%m-%d')
                           THEN 1 ELSE 0 END AS age,
                market_value_eur, previous_market_value_eur,
                coalesce(date_diff('day', previous_date, valuation_date), 0)
                    AS days_since_previous_valuation,
                target_market_value_eur, target_date
            FROM history
            WHERE target_market_value_eur IS NOT NULL
            """,
            output_dir / "gold" / "features.parquet",
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--output-dir", type=Path, default=Path("data"))
    args = parser.parse_args()
    build_gold(args.input_dir, args.output_dir)
    print(f"Gold Parquet tables written under {args.output_dir.resolve() / 'gold'}")


if __name__ == "__main__":
    main()
