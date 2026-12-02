from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.controllers.player_controller import router

app = FastAPI(title="Football Market Value API", version="0.1.0")

# Izinkan dashboard Next.js lokal memanggil API saat pengembangan.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
