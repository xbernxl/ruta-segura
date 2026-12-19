import httpx

from app.core.config import get_settings
from app.schemas.alert import SafeRouteOption, SafeRouteRequest
from app.services.trust_score import haversine_distance_m

OSRM_PROFILE_MAP = {
    "peaton": "foot",
    "bici": "bike",
    "moto": "driving",
    "carro": "driving",
}


async def calculate_safe_routes(
    request: SafeRouteRequest,
    active_risk_points: list[dict],
) -> list[SafeRouteOption]:
    """
    Consulta rutas alternativas en OSRM y las puntúa según cercanía a reportes
    activos y zonas calientes para recomendar la ruta más segura.
    Nota: Para penalización nativa a nivel de segmento vial, conectar un servidor
    propio de Valhalla o OSRM con perfiles Lua personalizados.
    """
    settings = get_settings()
    profile = OSRM_PROFILE_MAP.get(request.transport_mode, "foot")
    coords = f"{request.origin_lng},{request.origin_lat};{request.dest_lng},{request.dest_lat}"
    url = f"{settings.osrm_base_url}/route/v1/{profile}/{coords}"

    params = {
        "alternatives": "true",
        "overview": "full",
        "geometries": "geojson",
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(url, params=params)
        response.raise_for_status()
        data = response.json()

    routes = data.get("routes", [])
    scored_routes: list[SafeRouteOption] = []

    for idx, route in enumerate(routes):
        # GeoJSON usa [lng, lat]; Leaflet usa [lat, lng]
        raw_coords = route.get("geometry", {}).get("coordinates", [])
        leaflet_coords = [[pt[1], pt[0]] for pt in raw_coords]

        risk_score, warnings_count = _score_route_against_risks(
            leaflet_coords, active_risk_points
        )

        scored_routes.append(
            SafeRouteOption(
                label=f"Alternativa {idx + 1}",
                distance_m=round(route.get("distance", 0.0), 1),
                duration_s=round(route.get("duration", 0.0), 1),
                risk_score=risk_score,
                warnings_count=warnings_count,
                geometry=leaflet_coords,
            )
        )

    if request.avoid_risk_zones:
        scored_routes.sort(key=lambda r: (r.risk_score, r.duration_s))
        if scored_routes:
            scored_routes[0].label = "Ruta más segura sugerida"

    return scored_routes


def _score_route_against_risks(
    route_coords: list[list[float]],
    risk_points: list[dict],
    danger_buffer_m: float = 180.0,
) -> tuple[float, int]:
    """Calcula un índice de riesgo muestreando los nodos de la ruta."""
    if not route_coords or not risk_points:
        return 0.0, 0

    sampled = route_coords[:: max(len(route_coords) // 40, 1)]
    triggered_ids = set()
    total_risk = 0.0

    for point in risk_points:
        p_id = str(point.get("id"))
        if p_id in triggered_ids:
            continue
        p_lat = float(point["lat"])
        p_lng = float(point["lng"])
        weight = float(point.get("trust_score") or point.get("risk_weight") or 1.0)

        for r_lat, r_lng in sampled:
            if haversine_distance_m(r_lat, r_lng, p_lat, p_lng) <= danger_buffer_m:
                triggered_ids.add(p_id)
                total_risk += weight
                break

    return round(total_risk, 2), len(triggered_ids)
