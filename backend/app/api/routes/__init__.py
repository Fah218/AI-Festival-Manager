"""Top-level API router aggregating Step 5 read-only endpoints."""

from fastapi import APIRouter

from .auth import router as auth_router
from .crises import router as crises_router
from .events import router as events_router
from .festival import router as festival_router
from .finance import router as finance_router
from .health import router as health_router
from .venues import router as venues_router
from .volunteers import router as volunteers_router

api_router = APIRouter(prefix="/api")
api_router.include_router(health_router)
api_router.include_router(festival_router)
api_router.include_router(events_router)
api_router.include_router(venues_router)
api_router.include_router(volunteers_router)
api_router.include_router(finance_router)
api_router.include_router(crises_router)
api_router.include_router(auth_router)
