from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Ruta Segura API"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"

    database_url: str = (
        "postgresql+asyncpg://rutasegura:rutasegura_dev@localhost:5432/rutasegura_db"
    )
    secret_key: str = "cambia-esta-clave-en-produccion"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Enrutamiento open-source (OSRM / Valhalla)
    osrm_base_url: str = "https://router.project-osrm.org"

    # Parámetros de riesgo y reportes en vivo
    default_report_ttl_minutes: int = 90
    max_gps_report_distance_m: float = 350.0
    default_alert_radius_m: int = 200

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
