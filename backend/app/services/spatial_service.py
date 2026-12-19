from datetime import datetime, timezone
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def query_nearby_live_reports(
    db: AsyncSession,
    lat: float,
    lng: float,
    radius_m: int = 2000,
    transport_mode: str | None = None,
    min_trust: float = 0.25,
) -> list[dict]:
    """
    Consulta reportes activos en un radio dado usando PostGIS ST_DWithin
    sobre el índice espacial GIST.
    """
    now = datetime.now(timezone.utc)
    conditions = [
        "is_active = TRUE",
        "expires_at > :now",
        "trust_score >= :min_trust",
        """ST_DWithin(
            location,
            ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography,
            :radius_m
        )""",
    ]
    params: dict = {
        "lat": float(lat),
        "lng": float(lng),
        "radius_m": float(radius_m),
        "now": now,
        "min_trust": float(min_trust),
    }

    if transport_mode and transport_mode != "todos":
        conditions.append("(transport_mode = 'todos' OR transport_mode = :transport_mode)")
        params["transport_mode"] = transport_mode

    where_sql = "\n          AND ".join(conditions)

    sql = text(
        f"""
        SELECT
            id,
            modality,
            transport_mode,
            severity,
            description,
            ST_Y(location::geometry) AS lat,
            ST_X(location::geometry) AS lng,
            trust_score::float AS trust_score,
            confirmations_yes,
            confirmations_no,
            is_active,
            ST_Distance(
                location,
                ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography
            ) AS distance_m,
            created_at,
            expires_at
        FROM live_reports
        WHERE {where_sql}
        ORDER BY distance_m ASC
        LIMIT 200
        """
    )

    result = await db.execute(sql, params)
    return [dict(row._mapping) for row in result.fetchall()]


async def query_historical_zones(
    db: AsyncSession,
    lat: float | None = None,
    lng: float | None = None,
    radius_m: int = 5000,
    time_slot: str | None = None,
    transport_mode: str | None = None,
    modality: str | None = None,
) -> list[dict]:
    """
    Consulta zonas históricas agregadas (capa de calor) filtradas por ubicación,
    franja horaria, modo de transporte y modalidad.
    """
    conditions: list[str] = ["1 = 1"]
    params: dict = {}

    if time_slot and time_slot != "todas":
        conditions.append("time_slot = :time_slot")
        params["time_slot"] = time_slot

    if transport_mode and transport_mode != "todos":
        conditions.append("(transport_mode = 'todos' OR transport_mode = :transport_mode)")
        params["transport_mode"] = transport_mode

    if modality:
        conditions.append("modality = :modality")
        params["modality"] = modality

    if lat is not None and lng is not None:
        conditions.append(
            """ST_DWithin(
                centroid,
                ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography,
                :radius_m
            )"""
        )
        params.update(
            {
                "lat": float(lat),
                "lng": float(lng),
                "radius_m": float(radius_m),
            }
        )

    where_sql = "\n          AND ".join(conditions)

    sql = text(
        f"""
        SELECT
            id,
            city,
            locality,
            neighborhood,
            modality,
            transport_mode,
            time_slot,
            incident_count,
            risk_weight::float AS risk_weight,
            ST_Y(centroid::geometry) AS lat,
            ST_X(centroid::geometry) AS lng,
            radius_m,
            source,
            period_label
        FROM historical_zones
        WHERE {where_sql}
        ORDER BY risk_weight DESC
        LIMIT 300
        """
    )

    result = await db.execute(sql, params)
    return [dict(row._mapping) for row in result.fetchall()]
