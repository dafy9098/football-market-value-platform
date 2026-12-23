"""Attach FC 26 game ratings (pace, shooting, ...) to Transfermarkt players by a surrogate key.

There is no shared id, so each player gets a key built from a normalised name plus one
disambiguator, tried from strongest to weakest:
  Names are compared as: full name, first+last word, first two words, initial+last word.
  1. name + date of birth   (when the FC file has a birth date)
  2. name + current club
  3. name + age (within one year, ages taken at --fc-date)
A match is kept only when the key is unique on BOTH sides, so ambiguous names stay unmatched
instead of getting someone else's ratings. Display only; the model does not use these.

Usage:
  python data_pipeline/build_fc_ratings.py --fc-csv path/to/fc26.csv [--fc-date 2025-09-26]
Writes data/gold/player_ratings.parquet and prints the match rate and which columns it used.
"""

import argparse
import re
import unicodedata
from pathlib import Path

import pandas as pd

NAME_COLS = ["long_name", "name", "full_name", "player_name", "player", "short_name"]
CLUB_COLS = ["club_name", "club", "team", "team_name"]
DOB_COLS = ["dob", "date_of_birth", "birth_date", "birthdate"]
AGE_COLS = ["age"]
RATING_COLS = {
    "pace": ["pace", "pac", "pace_total"],
    "shooting": ["shooting", "sho", "shooting_total"],
    "passing": ["passing", "pas", "passing_total"],
    "dribbling": ["dribbling", "dri", "dribbling_total"],
    "defending": ["defending", "def", "defending_total"],
    "physical": ["physical", "physic", "phy", "physicality", "physical_total"],
    "overall": ["overall", "ovr", "overall_rating"],
}
CLUB_STOP = {"fc", "cf", "afc", "sc", "ac", "as", "ss", "us", "sk", "bk", "the", "de", "club"}


def norm(text: object) -> str:
    if not isinstance(text, str):
        return ""
    s = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def name_form(text: object, form: str) -> str:
    """full name, first+last, first two words, or initial + last word ('K. Mbappe')."""
    words = norm(text).split()
    if not words or form == "full":
        return " ".join(words)
    if len(words) < 2:
        return ""
    if form == "f2":
        return f"{words[0]} {words[1]}"
    return f"{words[0]} {words[-1]}" if form == "fl" else f"{words[0][0]} {words[-1]}"


def club_key(text: object) -> str:
    words = [w for w in norm(text).split() if w not in CLUB_STOP]
    return " ".join(words)


def pick(columns: list[str], options: list[str]) -> str | None:
    lower = {c.lower(): c for c in columns}
    return next((lower[o] for o in options if o in lower), None)


def unique_pairs(left: pd.DataFrame, right: pd.DataFrame, key: str) -> pd.DataFrame:
    """Rows of left/right whose key appears exactly once on each side, joined."""
    lu = left[left[key] != ""].drop_duplicates(key, keep=False)
    ru = right[right[key] != ""].drop_duplicates(key, keep=False)
    return lu.merge(ru, on=key, suffixes=("_tm", "_fc"))


def build(raw_dir: Path, gold_dir: Path, fc_csv: Path, fc_date: str) -> Path:
    tm = pd.read_csv(raw_dir / "players.csv")
    fc = pd.read_csv(fc_csv, low_memory=False)
    cols = list(fc.columns)
    name_cols = [c for o in NAME_COLS for c in cols if c.lower() == o]
    rating_cols = {k: pick(cols, v) for k, v in RATING_COLS.items()}
    missing = [k for k in ("pace", "shooting", "passing", "dribbling", "defending", "physical")
               if rating_cols[k] is None]
    if not name_cols or missing:
        raise SystemExit(f"FC file columns not recognised (names {name_cols}, missing {missing}). "
                         f"Columns are: {cols}")
    club_col, dob_col, age_col = pick(cols, CLUB_COLS), pick(cols, DOB_COLS), pick(cols, AGE_COLS)
    print(f"names={name_cols} club={club_col} dob={dob_col} age={age_col}")

    tm = tm.rename(columns={"player_id": "tm_id"})
    tm["dob"] = pd.to_datetime(tm["date_of_birth"], errors="coerce")
    tm["club_k"] = tm["current_club_name"].map(club_key)
    ref = pd.Timestamp(fc_date)
    tm["age_fc"] = ((ref - tm["dob"]).dt.days / 365.25).round()

    fc = fc.reset_index(drop=True)
    fc["fc_row"] = fc.index
    fc["club_k"] = fc[club_col].map(club_key) if club_col else ""
    fc["dob"] = pd.to_datetime(fc[dob_col], errors="coerce") if dob_col else pd.NaT
    fc["age_fc"] = pd.to_numeric(fc[age_col], errors="coerce") if age_col else float("nan")

    matches = []
    taken_tm: set[int] = set()
    taken_fc: set[int] = set()

    def collect(frame: pd.DataFrame, how: str) -> None:
        frame = frame[~frame["tm_id"].isin(taken_tm) & ~frame["fc_row"].isin(taken_fc)]
        frame = frame.drop_duplicates("tm_id", keep=False).drop_duplicates("fc_row", keep=False)
        taken_tm.update(frame["tm_id"])
        taken_fc.update(frame["fc_row"])
        matches.append(frame[["tm_id", "fc_row"]].assign(matched_by=how))

    for name_col, form in [(n, g) for g in ("full", "fl", "f2", "il") for n in name_cols]:
        t = tm.assign(name_k=tm["name"].map(lambda x, g=form: name_form(x, g)))
        f = fc.assign(name_k=fc[name_col].map(lambda x, g=form: name_form(x, g)))
        t.loc[t["name_k"] == "", "name_k"] = "?"
        f.loc[f["name_k"] == "", "name_k"] = "!"
        if dob_col:
            t["k"] = t["name_k"] + "|" + t["dob"].dt.strftime("%Y-%m-%d").fillna("")
            f["k"] = f["name_k"] + "|" + f["dob"].dt.strftime("%Y-%m-%d").fillna("")
            t.loc[t["dob"].isna(), "k"] = ""
            f.loc[f["dob"].isna(), "k"] = ""
            collect(unique_pairs(t[["tm_id", "k"]], f[["fc_row", "k"]], "k"), "name+dob")
        if club_col:
            t["k"] = t["name_k"] + "|" + t["club_k"]
            f["k"] = f["name_k"] + "|" + f["club_k"]
            t.loc[t["club_k"] == "", "k"] = ""
            f.loc[f["club_k"] == "", "k"] = ""
            collect(unique_pairs(t[["tm_id", "k"]], f[["fc_row", "k"]], "k"), "name+club")
        if age_col or dob_col:
            for shift in (0, -1, 1):
                t["k"] = t["name_k"] + "|" + (t["age_fc"] + shift).astype("Int64").astype(str)
                f["k"] = f["name_k"] + "|" + f["age_fc"].round().astype("Int64").astype(str)
                t.loc[t["age_fc"].isna(), "k"] = ""
                f.loc[f["age_fc"].isna(), "k"] = ""
                collect(unique_pairs(t[["tm_id", "k"]], f[["fc_row", "k"]], "k"), "name+age")

    if not matches:
        raise SystemExit("No matches at all; check the FC file has names like players.csv.")
    link = pd.concat(matches, ignore_index=True)
    out = link.merge(fc[["fc_row", *[c for c in rating_cols.values() if c]]], on="fc_row")
    out = out.rename(columns={"tm_id": "player_id", **{v: k for k, v in rating_cols.items() if v}})
    keep = ["player_id", "matched_by", *[k for k in rating_cols if k in out.columns]]
    out = out[keep]
    for k in rating_cols:
        if k in out.columns:
            out[k] = pd.to_numeric(out[k], errors="coerce").round().astype("Int64")
    out = out.dropna(subset=["pace", "shooting", "passing", "dribbling", "defending", "physical"])
    gold_dir.mkdir(parents=True, exist_ok=True)
    path = gold_dir / "player_ratings.parquet"
    out.to_parquet(path, index=False)

    print(f"matched {len(out):,} of {len(tm):,} Transfermarkt players ({len(out) / len(tm):.1%})")
    print(out["matched_by"].value_counts().to_string())
    pred_path = gold_dir / "predictions.parquet"
    if pred_path.is_file():
        pred = pd.read_parquet(pred_path, columns=["player_id", "flag"])
        rising = pred[pred["flag"] == "Rising"]
        share = rising["player_id"].isin(out["player_id"]).mean()
        print(f"matched among Rising players: {share:.1%} of {len(rising):,}")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--fc-csv", type=Path, required=True)
    parser.add_argument(
        "--fc-date", default="2025-09-26", help="date the FC ratings describe (for ages)"
    )
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--gold-dir", type=Path, default=Path("data/gold"))
    args = parser.parse_args()
    build(args.raw_dir, args.gold_dir, args.fc_csv, args.fc_date)


if __name__ == "__main__":
    main()
