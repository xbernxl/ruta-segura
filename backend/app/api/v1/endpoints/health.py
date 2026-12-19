from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("")
async def health_check(db: AsyncSession = Depends(get_db)) -> dict:
    try:
        res = await db.execute(text("SELECT PostGIS_Version()"))
        postgis_version = res.scalar_one()
        return {"status": "ok", "database": "connected", "postgis": postgis_version}
    except Exception as exc:
        return {"status": "degraded", "database": "disconnected", "detail": str(exc)}
