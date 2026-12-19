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

    if request.avoid_risk_zones and scored_routes:
        fastest = min(scored_routes, key=lambda r: r.duration_s)
        scored_routes.sort(key=lambda r: (r.risk_score, r.duration_s))

        safest = scored_routes[0]
        if safest is fastest:
            safest.label = "Ruta más segura y rápida"
        else:
            extra_min = max(1, round((safest.duration_s - fastest.duration_s) / 60))
            safest.label = f"Ruta más segura (+{extra_min} min)"

        for idx, route in enumerate(scored_routes[1:], start=2):
            if route is fastest and route.risk_score > safest.risk_score:
                route.label = "Más rápida (mayor riesgo)"
            else:
                route.label = f"Alternativa {idx}"

    return scored_routes


def _score_route_against_risks(
    route_coords: list[list[float]],
    risk_points: list[dict],
    live_buffer_m: float = 200.0,
) -> tuple[float, int]:
    """Calcula un índice de riesgo respetando el radio real de cada zona y reportes en vivo."""
    if not route_coords or not risk_points:
        return 0.0, 0

    step = max(len(route_coords) // 120, 1)
    sampled = route_coords[::step]
    if route_coords[-1] != sampled[-1]:
        sampled.append(route_coords[-1])

    triggered_keys: set[str] = set()
    total_risk = 0.0

    for point in risk_points:
        kind = "hist" if "risk_weight" in point else "live"
        p_key = f"{kind}:{point.get('id')}"
        if p_key in triggered_keys:
            continue

        p_lat = float(point["lat"])
        p_lng = float(point["lng"])
        weight = float(point.get("trust_score") or point.get("risk_weight") or 1.0)
        buffer_m = float(point.get("radius_m") or live_buffer_m)

        for r_lat, r_lng in sampled:
            if haversine_distance_m(r_lat, r_lng, p_lat, p_lng) <= buffer_m:
                triggered_keys.add(p_key)
                total_risk += weight
                break

    return round(total_risk, 2), len(triggered_keys)
