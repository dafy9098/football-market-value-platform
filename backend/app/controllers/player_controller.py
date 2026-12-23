"""LAYER 1: CONTROLLER.

Receives HTTP requests, validates them, calls business logic, and returns JSON.
It contains no calculations and does not access the data-access layer directly.
"""

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse

from app.schemas import (
    Meta,
    Metrics,
    PlayerDetail,
    PlayerPage,
    PlayerProfile,
    Prediction,
    PredictRequest,
)
from app.services import player_service as service

router = APIRouter()


@router.get("/players", response_model=PlayerPage)
def get_players(
    search: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    flag: Literal["Rising", "Steady"] | None = Query(default=None),
    position: str | None = Query(default=None),
    league: str | None = Query(default=None, description="league code, e.g. GB1"),
    age_min: int | None = Query(default=None, ge=14, le=50),
    age_max: int | None = Query(default=None, ge=14, le=50),
    sort: Literal["value", "excess", "growth", "age", "name"] = Query(default="value"),
) -> PlayerPage:
    return service.list_players_page(
        search, limit, offset, flag=flag, position=position, league=league,
        age_min=age_min, age_max=age_max, sort=sort,
    )


@router.get("/meta", response_model=Meta)
def get_meta() -> Meta:
    return service.get_meta()


@router.get("/insights")
def get_insights() -> dict:
    return service.get_insights()


@router.get("/players/{player_id}", response_model=PlayerDetail)
def get_player(player_id: int) -> PlayerDetail:
    try:
        return service.get_player_detail(player_id)
    except service.PlayerNotFoundError:
        raise HTTPException(status_code=404, detail="Pemain tidak ditemukan") from None


@router.get("/players/{player_id}/profile", response_model=PlayerProfile)
def get_player_profile(player_id: int) -> PlayerProfile:
    try:
        return service.get_player_profile(player_id)
    except service.PlayerNotFoundError:
        raise HTTPException(status_code=404, detail="Pemain tidak ditemukan") from None


@router.post("/predict", response_model=Prediction)
def post_predict(body: PredictRequest) -> Prediction:
    try:
        return service.predict(body.player_id)
    except service.PlayerNotFoundError:
        raise HTTPException(status_code=404, detail="Pemain tidak ditemukan") from None


@router.get("/metrics", response_model=Metrics)
def get_metrics() -> Metrics:
    return service.get_metrics()


async def _sse_events(max_events: int | None, interval: float) -> AsyncIterator[str]:
    sent = 0
    while max_events is None or sent < max_events:
        payload = [p.model_dump(mode="json") for p in service.latest_predictions(5)]
        yield f"data: {json.dumps(payload)}\n\n"
        sent += 1
        await asyncio.sleep(interval)


@router.get("/stream/predictions")
async def stream_predictions(
    max_events: int | None = Query(default=None, description="untuk test: batasi jumlah event"),
    interval: float = Query(default=2.0, ge=0.0, le=60.0),
) -> StreamingResponse:
    return StreamingResponse(
        _sse_events(max_events, interval),
        media_type="text/event-stream",
    )
