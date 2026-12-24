"""Data contract (JSON shapes) used by every layer.

The frontend, controller, service, and repository agree on these models.
Changing this file changes the contract, so notify the whole team.
"""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


class Player(BaseModel):
    id: int
    name: str
    position: str
    club: str
    league: str
    age: int
    latest_market_value_eur: int
    # contract v2: optional profile fields (null when the data does not have them)
    image_url: str | None = None
    height_cm: int | None = None
    foot: str | None = None
    citizenship: str | None = None
    sub_position: str | None = None
    contract_expires: date | None = None
    peak_value_eur: int | None = None
    # contract v2: batch prediction, null until data_pipeline/score_players.py has run
    predicted_value_eur: int | None = None
    excess_growth: float | None = Field(
        default=None, description="predicted log growth minus the peer-group median"
    )
    flag: Literal["Rising", "Steady"] | None = None
    # contract v3: peer group used for the flag (null without batch predictions)
    peer_group: str | None = None
    peer_size: int | None = None


class PlayerPage(BaseModel):
    items: list[Player]
    total: int = Field(description="number of players matching the search, across all pages")
    limit: int
    offset: int
    
class Valuation(BaseModel):
    date: date
    market_value_eur: int


class PlayerDetail(Player):
    valuations: list[Valuation]


class PredictRequest(BaseModel):
    player_id: int = Field(description="ID pemain di dataset")


class Prediction(BaseModel):
    player_id: int
    player_name: str
    predicted_value_eur: int
    last_known_value_eur: int
    difference_eur: int = Field(description="prediksi dikurangi nilai terakhir")
    is_undervalued: bool = Field(description="deprecated: same as flag == 'Rising'")
    flag: Literal["Rising", "Steady"] = "Steady"
    excess_growth: float | None = None
    predicted_at: datetime
    model_version: str


class MetricBaseline(BaseModel):
    mae_log: float
    r2: float


class Metrics(BaseModel):
    model_name: str
    mae_log: float
    r2: float
    error_by_season: dict[str, float]
    persistence_baseline: MetricBaseline | None = None
    beats_persistence: bool | None = None


class Meta(BaseModel):
    """contract v3: what the data is and how fresh it is."""

    data_as_of: date | None = Field(default=None, description="latest valuation date in the data")
    players_total: int
    players_scored: int = Field(description="players with a batch prediction")
    rising_total: int
    model_version: str | None = None
    source: str = "Transfermarkt valuations via Kaggle davidcariboo/player-scores (CC0)"


class ClubSeason(BaseModel):
    """contract v4: one season at one club (from appearances, valuations and transfers)."""

    season: str = Field(description="e.g. 2023/24, seasons run July to June")
    club: str
    value_eur: int | None = Field(default=None, description="valuation closest to season end")
    fee_eur: int | None = None
    fee_note: str | None = Field(
        default=None, description="Free or loan, Undisclosed, or null when no transfer is recorded"
    )
    games: int
    minutes: int
    goals: int
    assists: int


class RecentForm(BaseModel):
    """Match output over the 365 days before the data date."""

    games: int
    minutes: int
    goals: int
    assists: int
    goals_per_90: float | None = Field(default=None, description="null under 450 minutes")
    assists_per_90: float | None = Field(default=None, description="null under 450 minutes")


class AttributeValue(BaseModel):
    name: str
    value: int


class AttributeGroup(BaseModel):
    group: str
    items: list[AttributeValue]


class FcRatings(BaseModel):
    pace: int
    shooting: int
    passing: int
    dribbling: int
    defending: int
    physical: int
    overall: int | None = None
    matched_by: str = Field(description="link rule: name+dob, name+club or name+age")
    potential: int | None = None
    skill_moves: int | None = Field(default=None, description="1 to 5 stars")
    weak_foot: int | None = Field(default=None, description="1 to 5 stars")
    preferred_foot: str | None = None
    work_rate: str | None = None
    positions: list[str] = Field(default_factory=list)
    traits: list[str] = Field(default_factory=list)
    attributes: list[AttributeGroup] = Field(default_factory=list)


class ValueRank(BaseModel):
    rank: int = Field(description="1 is the most valuable in the peer group")
    peer_size: int
    top_percent: int = Field(description="smallest whole percent the player is in the top of")
    peer_group: str


class PlayerProfile(BaseModel):
    player_id: int
    recent: RecentForm | None = None
    clubs: list[ClubSeason] = Field(description="newest season first")
    value_rank: ValueRank | None = Field(default=None, description="latest value among peers")
    ratings: FcRatings | None = Field(default=None, description="FC 26 game ratings, optional")
