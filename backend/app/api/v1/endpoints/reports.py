from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from geoalchemy2.elements import WKTElement
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.rate_limit import SlidingWindowRateLimiter
from app.core.security import hash_device_token
from app.models.confirmation import ReportConfirmation
from app.models.report import LiveReport
from app.models.user import User
from app.schemas.report import LiveReportConfirm, LiveReportCreate, LiveReportPublic
from app.services.spatial_service import query_nearby_live_reports
from app.services.trust_score import (
    compute_initial_trust_score,
    extend_expiration,
    haversine_distance_m,
    recalculate_trust_score,
)
from app.services.ws_manager import ws_manager

router = APIRouter(prefix="/reports", tags=["Live Reports"])

_create_report_limiter = SlidingWindowRateLimiter(
    max_requests=3,
    window_seconds=300,
    detail="Has enviado demasiados reportes seguidos (máximo 3 cada 5 minutos).",
)
_confirm_report_limiter = SlidingWindowRateLimiter(
    max_requests=15,
    window_seconds=300,
    detail="Has realizado demasiadas validaciones seguidas.",
)


async def _get_or_create_anonymous_user(
    db: AsyncSession, device_token: str | None
) -> User | None:
    if not device_token:
        return None
    device_hash = hash_device_token(device_token)
    result = await db.execute(select(User).where(User.device_hash == device_hash))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(device_hash=device_hash)
        db.add(user)
        await db.flush()
    return user


@router.get("/nearby", response_model=list[LiveReportPublic])
async def get_nearby_reports(
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
    radius_m: int = Query(default=2500, ge=100, le=15000),
    transport_mode: str | None = Query(default=None),
    min_trust: float = Query(default=0.25, ge=0.0, le=1.0),
    db: AsyncSession = Depends(get_db),
) -> list[LiveReportPublic]:
    rows = await query_nearby_live_reports(
        db=db,
        lat=lat,
        lng=lng,
        radius_m=radius_m,
        transport_mode=transport_mode,
        min_trust=min_trust,
    )
    return [LiveReportPublic(**row) for row in rows]


@router.post("", response_model=LiveReportPublic, status_code=status.HTTP_201_CREATED)
async def create_live_report(
    payload: LiveReportCreate,
    request: Request,
    x_device_id: str | None = Header(default=None, alias="X-Device-Id"),
    db: AsyncSession = Depends(get_db),
) -> LiveReportPublic:
    _create_report_limiter.check(request, x_device_id)
    settings = get_settings()

    gps_distance_m: float | None = None
    if payload.reporter_lat is not None and payload.reporter_lng is not None:
        gps_distance_m = haversine_distance_m(
            payload.reporter_lat, payload.reporter_lng, payload.lat, payload.lng
        )
        if gps_distance_m > settings.max_gps_report_distance_m * 3:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Debes estar cerca de la ubicación para reportar un incidente en vivo.",
            )

    user = await _get_or_create_anonymous_user(db, x_device_id)
    user_rep = float(user.reputation_score) if user else 1.0
    trust_score = compute_initial_trust_score(user_rep, gps_distance_m)

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=settings.default_report_ttl_minutes)

    report = LiveReport(
        reporter_id=user.id if user else None,
        modality=payload.modality,
        transport_mode=payload.transport_mode,
        severity=payload.severity,
        description=payload.description,
        location=WKTElement(f"POINT({payload.lng} {payload.lat})", srid=4326),
        reporter_gps_distance_m=gps_distance_m,
        trust_score=trust_score,
        created_at=now,
        expires_at=expires_at,
    )
    db.add(report)

    if user:
        user.total_reports += 1

    await db.commit()
    await db.refresh(report)

    public_report = LiveReportPublic(
        id=report.id,
        modality=report.modality,
        transport_mode=report.transport_mode,
        severity=report.severity,
        description=report.description,
        lat=payload.lat,
        lng=payload.lng,
        trust_score=float(report.trust_score),
        confirmations_yes=report.confirmations_yes,
        confirmations_no=report.confirmations_no,
        is_active=report.is_active,
        distance_m=0.0,
        created_at=report.created_at,
        expires_at=report.expires_at,
    )

    await ws_manager.broadcast_report_event(
        "new_report", public_report.model_dump(mode="json")
    )
    return public_report


@router.post("/{report_id}/confirm", response_model=LiveReportPublic)
async def confirm_live_report(
    report_id: UUID,
    payload: LiveReportConfirm,
    request: Request,
    x_device_id: str | None = Header(default=None, alias="X-Device-Id"),
    db: AsyncSession = Depends(get_db),
) -> LiveReportPublic:
    """Confirmación cruzada estilo Waze: ¿Sigues viendo riesgo aquí? Sí / No."""
    _confirm_report_limiter.check(request, x_device_id)
    result = await db.execute(select(LiveReport).where(LiveReport.id == report_id))
    report = result.scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=404, detail="Reporte no encontrado.")

    user = await _get_or_create_anonymous_user(db, x_device_id)

    # Evitar doble voto del mismo dispositivo si envió X-Device-Id
    if user is not None:
        existing_vote = await db.execute(
            select(ReportConfirmation).where(
                ReportConfirmation.report_id == report_id,
                ReportConfirmation.user_id == user.id,
            )
        )
        if existing_vote.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=409,
                detail="Ya confirmaste o descartaste este reporte.",
            )

    # Extraer coordenadas exactas desde PostGIS para respuesta y validación
    from sqlalchemy import text

    coord_row = (
        await db.execute(
            text(
                "SELECT ST_Y(location::geometry) AS lat, ST_X(location::geometry) AS lng "
                "FROM live_reports WHERE id = :rid"
            ),
            {"rid": report_id},
        )
    ).mappings().one()
    r_lat, r_lng = float(coord_row["lat"]), float(coord_row["lng"])

    voter_dist: float | None = None
    if payload.voter_lat is not None and payload.voter_lng is not None:
        voter_dist = haversine_distance_m(payload.voter_lat, payload.voter_lng, r_lat, r_lng)

    confirmation = ReportConfirmation(
        report_id=report.id,
        user_id=user.id if user else None,
        still_present=payload.still_present,
        voter_distance_m=voter_dist,
    )
    db.add(confirmation)

    if payload.still_present:
        report.confirmations_yes += 1
        report.expires_at = extend_expiration(report.expires_at, extra_minutes=20)
    else:
        report.confirmations_no += 1

    new_score, still_active = recalculate_trust_score(
        current_score=float(report.trust_score),
        confirmations_yes=report.confirmations_yes,
        confirmations_no=report.confirmations_no,
        created_at=report.created_at,
        expires_at=report.expires_at,
    )
    report.trust_score = new_score
    report.is_active = still_active

    await db.commit()
    await db.refresh(report)

    public_report = LiveReportPublic(
        id=report.id,
        modality=report.modality,
        transport_mode=report.transport_mode,
        severity=report.severity,
        description=report.description,
        lat=r_lat,
        lng=r_lng,
        trust_score=float(report.trust_score),
        confirmations_yes=report.confirmations_yes,
        confirmations_no=report.confirmations_no,
        is_active=report.is_active,
        created_at=report.created_at,
        expires_at=report.expires_at,
    )

    event_name = "report_updated" if report.is_active else "report_expired"
    await ws_manager.broadcast_report_event(
        event_name, public_report.model_dump(mode="json")
    )
    return public_report
