"""LAYER 1: CONTROLLER.

Menerima request HTTP, memvalidasi, memanggil business logic, mengembalikan JSON.
Tidak berisi perhitungan dan tidak menyentuh data access langsung.
"""

import asyncio
import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse

from app.schemas import Metrics, Player, PlayerDetail, Prediction, PredictRequest
from app.services import player_service as service

router = APIRouter()


@router.get("/players", response_model=list[Player])
def get_players(search: str | None = Query(default=None)) -> list[Player]:
    return service.list_players(search)


@router.get("/players/{player_id}", response_model=PlayerDetail)
def get_player(player_id: int) -> PlayerDetail:
    try:
        return service.get_player_detail(player_id)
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
        payload = [p.model_dump() for p in service.latest_predictions(5)]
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
