from typing import Literal
from uuid import UUID

from pydantic import BaseModel

TimeSlotType = Literal["madrugada", "manana", "tarde", "noche"]


class HistoricalZonePublic(BaseModel):
    id: UUID
    city: str
    locality: str
    neighborhood: str | None = None
    modality: str
    transport_mode: str
    time_slot: str
    incident_count: int
    risk_weight: float
    lat: float
    lng: float
    radius_m: int
    source: str | None = None
    period_label: str | None = None
