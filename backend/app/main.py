"""FastAPI application entry point for Festival.AI."""

from __future__ import annotations

from contextlib import asynccontextmanager
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select

from app.api.routes import api_router
from app.db.init_db import init_db
from app.db.seed import seed_database
from app.db.session import get_session
from app.models.festival import Festival


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    with get_session() as db:
        if (db.scalar(select(func.count(Festival.id))) or 0) == 0:
            seed_database(session=db)
    yield


def _get_cors_origins() -> list[str]:
    raw = os.getenv("CORS_ORIGINS", "")
    origins = {origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()}
    origins.update({
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://ai-festival-manager.vercel.app",
    })
    return list(origins)


app = FastAPI(
    title="Festival.AI API",
    description="Backend API for Festival.AI — AI-Powered College Festival Crisis Management System.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_get_cors_origins(),
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)
