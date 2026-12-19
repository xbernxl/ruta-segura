from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.historical import HistoricalZonePublic
from app.services.spatial_service import query_historical_zones

router = APIRouter(prefix="/historical", tags=["Historical Risk Layer"])


@router.get("/zones", response_model=list[HistoricalZonePublic])
async def list_historical_zones(
    lat: float | None = Query(default=None, ge=-90, le=90),
    lng: float | None = Query(default=None, ge=-180, le=180),
    radius_m: int = Query(default=5000, ge=250, le=25000),
    time_slot: str | None = Query(
        default=None, description="madrugada | manana | tarde | noche"
    ),
    transport_mode: str | None = Query(
        default=None, description="peaton | bici | moto | carro | todos"
    ),
    modality: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> list[HistoricalZonePublic]:
    rows = await query_historical_zones(
        db=db,
        lat=lat,
        lng=lng,
        radius_m=radius_m,
        time_slot=time_slot,
        transport_mode=transport_mode,
        modality=modality,
    )
    return [HistoricalZonePublic(**row) for row in rows]
