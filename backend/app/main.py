import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.requests import Request
from fastapi.responses import JSONResponse

from app.controllers.player_controller import router
from app.data_access.player_repository import DataUnavailableError
from app.services.player_service import ModelUnavailableError

app = FastAPI(title="Football Market Value API", version="0.1.0")

# Allow the dashboard to call the API. Set CORS_ORIGINS (comma-separated) in production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ORIGINS", "http://localhost:3000").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.exception_handler(DataUnavailableError)
@app.exception_handler(ModelUnavailableError)
async def unavailable_artifact(request: Request, exc: RuntimeError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
