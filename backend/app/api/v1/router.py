from fastapi import APIRouter

from app.api.v1.endpoints import health, historical, reports, routes, tts, ws

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(reports.router)
api_router.include_router(historical.router)
api_router.include_router(routes.router)
api_router.include_router(tts.router)
api_router.include_router(ws.router)
