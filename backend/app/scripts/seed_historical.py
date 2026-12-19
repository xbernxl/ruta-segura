"""
Carga de zonas históricas agregadas de Bogotá basadas en reportes públicos
de la Secretaría Distrital de Seguridad, Convivencia y Justicia y Concejo de Bogotá
(sin señalar direcciones exactas de residencias privadas).

Ejecución:
    docker compose exec backend python -m app.scripts.seed_historical
"""

import asyncio

from geoalchemy2.elements import WKTElement
from sqlalchemy import text

from app.core.database import AsyncSessionLocal
from app.models.historical_zone import HistoricalZone

BOGOTA_RISK_ZONES = [
    # --- LOS MÁRTIRES ---
    {
        "locality": "Los Mártires",
        "neighborhood": "Barrio Santa Fe / La Favorita",
        "modality": "atraco_armado",
        "transport_mode": "peaton",
        "time_slot": "noche",
        "incident_count": 94,
        "risk_weight": 0.95,
        "lat": 4.6118,
        "lng": -74.0806,
        "radius_m": 380,
    },
    {
        "locality": "Los Mártires",
        "neighborhood": "San Victorino / Plaza de la Mariposa",
        "modality": "cosquilleo",
        "transport_mode": "peaton",
        "time_slot": "tarde",
        "incident_count": 112,
        "risk_weight": 0.92,
        "lat": 4.6022,
        "lng": -74.0793,
        "radius_m": 340,
    },
    {
        "locality": "Los Mártires",
        "neighborhood": "Ricaurte / Calle 13",
        "modality": "hurto_bici",
        "transport_mode": "bici",
        "time_slot": "madrugada",
        "incident_count": 63,
        "risk_weight": 0.85,
        "lat": 4.6129,
        "lng": -74.0931,
        "radius_m": 350,
    },
    {
        "locality": "Los Mártires",
        "neighborhood": "Paloquemao / Av. Caracas",
        "modality": "raponazo",
        "transport_mode": "carro",
        "time_slot": "tarde",
        "incident_count": 71,
        "risk_weight": 0.84,
        "lat": 4.6176,
        "lng": -74.0871,
        "radius_m": 320,
    },
    # --- SANTA FE ---
    {
        "locality": "Santa Fe",
        "neighborhood": "Las Nieves / La Capuchina",
        "modality": "cosquilleo",
        "transport_mode": "peaton",
        "time_slot": "tarde",
        "incident_count": 88,
        "risk_weight": 0.90,
        "lat": 4.6069,
        "lng": -74.0721,
        "radius_m": 350,
    },
    {
        "locality": "Santa Fe",
        "neighborhood": "Las Cruces",
        "modality": "atraco_armado",
        "transport_mode": "peaton",
        "time_slot": "noche",
        "incident_count": 76,
        "risk_weight": 0.89,
        "lat": 4.5906,
        "lng": -74.0789,
        "radius_m": 360,
    },
    {
        "locality": "Santa Fe",
        "neighborhood": "San Diego / Calle 26",
        "modality": "raponazo",
        "transport_mode": "peaton",
        "time_slot": "noche",
        "incident_count": 64,
        "risk_weight": 0.82,
        "lat": 4.6152,
        "lng": -74.0695,
        "radius_m": 310,
    },
    # --- KENNEDY ---
    {
        "locality": "Kennedy",
        "neighborhood": "María Paz / Entorno Corabastos",
        "modality": "atraco_armado",
        "transport_mode": "todos",
        "time_slot": "madrugada",
        "incident_count": 124,
        "risk_weight": 0.96,
        "lat": 4.6331,
        "lng": -74.1566,
        "radius_m": 450,
    },
    {
        "locality": "Kennedy",
        "neighborhood": "Patio Bonito / Av. Ciudad de Cali",
        "modality": "atraco_armado",
        "transport_mode": "peaton",
        "time_slot": "noche",
        "incident_count": 108,
        "risk_weight": 0.94,
        "lat": 4.6416,
        "lng": -74.1672,
        "radius_m": 420,
    },
    {
        "locality": "Kennedy",
        "neighborhood": "Castilla / Av. Américas",
        "modality": "hurto_moto",
        "transport_mode": "moto",
        "time_slot": "noche",
        "incident_count": 79,
        "risk_weight": 0.86,
        "lat": 4.6435,
        "lng": -74.1422,
        "radius_m": 380,
    },
    {
        "locality": "Kennedy",
        "neighborhood": "Tintalito / Gran Britalia",
        "modality": "raponazo",
        "transport_mode": "peaton",
        "time_slot": "manana",
        "incident_count": 68,
        "risk_weight": 0.81,
        "lat": 4.6248,
        "lng": -74.1684,
        "radius_m": 360,
    },
    # --- CIUDAD BOLÍVAR ---
    {
        "locality": "Ciudad Bolívar",
        "neighborhood": "Lucero / Sierra Morena",
        "modality": "atraco_armado",
        "transport_mode": "peaton",
        "time_slot": "noche",
        "incident_count": 84,
        "risk_weight": 0.91,
        "lat": 4.5592,
        "lng": -74.1511,
        "radius_m": 440,
    },
    {
        "locality": "Ciudad Bolívar",
        "neighborhood": "Perdomo / Autopista Sur",
        "modality": "hurto_moto",
        "transport_mode": "moto",
        "time_slot": "noche",
        "incident_count": 61,
        "risk_weight": 0.83,
        "lat": 4.5872,
        "lng": -74.1642,
        "radius_m": 380,
    },
    # --- CHAPINERO ---
    {
        "locality": "Chapinero",
        "neighborhood": "Chapinero Central / Marly",
        "modality": "raponazo",
        "transport_mode": "peaton",
        "time_slot": "noche",
        "incident_count": 82,
        "risk_weight": 0.85,
        "lat": 4.6372,
        "lng": -74.0652,
        "radius_m": 340,
    },
    {
        "locality": "Chapinero",
        "neighborhood": "Zona T / Espartillal / Antiguo Country",
        "modality": "cosquilleo",
        "transport_mode": "peaton",
        "time_slot": "noche",
        "incident_count": 77,
        "risk_weight": 0.81,
        "lat": 4.6669,
        "lng": -74.0537,
        "radius_m": 320,
    },
    {
        "locality": "Chapinero",
        "neighborhood": "Entorno Javeriana / Av. Caracas",
        "modality": "raponazo",
        "transport_mode": "peaton",
        "time_slot": "tarde",
        "incident_count": 59,
        "risk_weight": 0.76,
        "lat": 4.6285,
        "lng": -74.0653,
        "radius_m": 300,
    },
    # --- SUBA ---
    {
        "locality": "Suba",
        "neighborhood": "El Rincón / Av. Suba",
        "modality": "raponazo",
        "transport_mode": "peaton",
        "time_slot": "noche",
        "incident_count": 89,
        "risk_weight": 0.87,
        "lat": 4.7243,
        "lng": -74.0934,
        "radius_m": 400,
    },
    {
        "locality": "Suba",
        "neighborhood": "Portal Suba / Villa Elisa",
        "modality": "hurto_moto",
        "transport_mode": "moto",
        "time_slot": "noche",
        "incident_count": 73,
        "risk_weight": 0.82,
        "lat": 4.7468,
        "lng": -74.0947,
        "radius_m": 390,
    },
    {
        "locality": "Suba",
        "neighborhood": "Ciclorruta Av. Ciudad de Cali / Suba",
        "modality": "hurto_bici",
        "transport_mode": "bici",
        "time_slot": "madrugada",
        "incident_count": 54,
        "risk_weight": 0.77,
        "lat": 4.7392,
        "lng": -74.1045,
        "radius_m": 340,
    },
    # --- ENGATIVÁ ---
    {
        "locality": "Engativá",
        "neighborhood": "Boyacá Real / Av. Boyacá",
        "modality": "hurto_moto",
        "transport_mode": "moto",
        "time_slot": "noche",
        "incident_count": 74,
        "risk_weight": 0.83,
        "lat": 4.6912,
        "lng": -74.0982,
        "radius_m": 380,
    },
    {
        "locality": "Engativá",
        "neighborhood": "Florencia / Calle 72",
        "modality": "raponazo",
        "transport_mode": "peaton",
        "time_slot": "tarde",
        "incident_count": 57,
        "risk_weight": 0.75,
        "lat": 4.7024,
        "lng": -74.1068,
        "radius_m": 340,
    },
    # --- USAQUÉN ---
    {
        "locality": "Usaquén",
        "neighborhood": "Santa Bárbara Occidental / Cra. 7a",
        "modality": "hurto_bici",
        "transport_mode": "bici",
        "time_slot": "manana",
        "incident_count": 52,
        "risk_weight": 0.74,
        "lat": 4.6989,
        "lng": -74.0419,
        "radius_m": 330,
    },
    {
        "locality": "Usaquén",
        "neighborhood": "Cedritos / Autopista Norte",
        "modality": "hurto_moto",
        "transport_mode": "moto",
        "time_slot": "noche",
        "incident_count": 63,
        "risk_weight": 0.79,
        "lat": 4.7248,
        "lng": -74.0445,
        "radius_m": 360,
    },
    # --- TEUSAQUILLO / PUENTE ARANDA ---
    {
        "locality": "Teusaquillo",
        "neighborhood": "Galerías / Av. NQS",
        "modality": "hurto_bici",
        "transport_mode": "bici",
        "time_slot": "manana",
        "incident_count": 46,
        "risk_weight": 0.71,
        "lat": 4.6426,
        "lng": -74.0738,
        "radius_m": 300,
    },
    {
        "locality": "Puente Aranda",
        "neighborhood": "Zona Industrial / Av. Américas",
        "modality": "hurto_moto",
        "transport_mode": "moto",
        "time_slot": "noche",
        "incident_count": 66,
        "risk_weight": 0.80,
        "lat": 4.6238,
        "lng": -74.1112,
        "radius_m": 370,
    },
    {
        "locality": "Antonio Nariño",
        "neighborhood": "Restrepo / Av. Caracas",
        "modality": "cosquilleo",
        "transport_mode": "peaton",
        "time_slot": "tarde",
        "incident_count": 72,
        "risk_weight": 0.84,
        "lat": 4.5858,
        "lng": -74.1014,
        "radius_m": 340,
    },
]


async def seed() -> None:
    async with AsyncSessionLocal() as session:
        # Limpiar cargas previas de ejemplo para evitar duplicados al re-ejecutar
        await session.execute(
            text(
                "DELETE FROM historical_zones "
                "WHERE source LIKE 'Datos Abiertos%' OR source LIKE 'Secretaría de Seguridad%'"
            )
        )

        for item in BOGOTA_RISK_ZONES:
            lat = item["lat"]
            lng = item["lng"]
            zone = HistoricalZone(
                city="Bogotá",
                locality=item["locality"],
                neighborhood=item["neighborhood"],
                modality=item["modality"],
                transport_mode=item["transport_mode"],
                time_slot=item["time_slot"],
                incident_count=item["incident_count"],
                risk_weight=item["risk_weight"],
                centroid=WKTElement(f"POINT({lng} {lat})", srid=4326),
                radius_m=item["radius_m"],
                source="Secretaría de Seguridad / Concejo de Bogotá (Agregado)",
                period_label="2024-2026",
            )
            session.add(zone)

        await session.commit()

    print(f"Cargadas {len(BOGOTA_RISK_ZONES)} zonas históricas críticas de Bogotá.")


if __name__ == "__main__":
    asyncio.run(seed())
