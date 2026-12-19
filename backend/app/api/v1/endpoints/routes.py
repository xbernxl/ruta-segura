from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.alert import SafeRouteOption, SafeRouteRequest
from app.services.routing_service import calculate_safe_routes
from app.services.spatial_service import query_historical_zones, query_nearby_live_reports

router = APIRouter(prefix="/routes", tags=["Safe Routing"])


@router.post("/safe", response_model=list[SafeRouteOption])
async def suggest_safe_routes(
    payload: SafeRouteRequest,
    db: AsyncSession = Depends(get_db),
) -> list[SafeRouteOption]:
    mid_lat = (payload.origin_lat + payload.dest_lat) / 2
    mid_lng = (payload.origin_lng + payload.dest_lng) / 2

    live_points = await query_nearby_live_reports(
        db=db,
        lat=mid_lat,
        lng=mid_lng,
        radius_m=8000,
        transport_mode=payload.transport_mode,
    )
    historical_points = await query_historical_zones(
        db=db,
        lat=mid_lat,
        lng=mid_lng,
        radius_m=8000,
        transport_mode=payload.transport_mode,
    )

    try:
        return await calculate_safe_routes(payload, live_points + historical_points)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"No se pudo consultar el motor de enrutamiento (OSRM): {exc}",
        ) from exc
