from pydantic import BaseModel, Field

from app.schemas.report import LiveReportPublic


class WSAlertEvent(BaseModel):
    event: str = Field(..., examples=["new_report", "report_updated", "report_expired"])
    payload: LiveReportPublic


class SafeRouteRequest(BaseModel):
    origin_lat: float = Field(..., ge=-90, le=90)
    origin_lng: float = Field(..., ge=-180, le=180)
    dest_lat: float = Field(..., ge=-90, le=90)
    dest_lng: float = Field(..., ge=-180, le=180)
    transport_mode: str = "peaton"
    avoid_risk_zones: bool = True


class SafeRouteOption(BaseModel):
    label: str
    distance_m: float
    duration_s: float
    risk_score: float
    warnings_count: int
    geometry: list[list[float]]  # Lista de [lat, lng] para Leaflet
