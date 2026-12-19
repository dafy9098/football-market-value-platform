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
