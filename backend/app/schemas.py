"""Kontrak data (bentuk JSON) yang dipakai semua layer.

Frontend, controller, service, dan repository sepakat pada model ini.
Mengubah file ini = mengubah kontrak, jadi kabari seluruh tim.
"""

from datetime import date

from pydantic import BaseModel, Field


class Player(BaseModel):
    id: int
    name: str
    position: str
    club: str
    league: str
    age: int
    latest_market_value_eur: int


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
    is_undervalued: bool


class Metrics(BaseModel):
    model_name: str
    mae_log: float
    r2: float
    error_by_season: dict[str, float]
