"""MtGDecks FastAPI application."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .db import connect, migrate
from .routers import cards, decks


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Apply DB column migrations on startup (no-op if already up to date).
    conn = connect()
    try:
        migrate(conn)
    finally:
        conn.close()
    yield


app = FastAPI(
    title="MtGDecks API",
    version="0.1.0",
    description="Local-first MTG deck builder backend.",
    lifespan=lifespan,
)

# Allow the SvelteKit dev server (and local tools) to call the API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(cards.router)
app.include_router(decks.router)


@app.get("/api/health", tags=["meta"])
def health():
    return {"status": "ok"}
