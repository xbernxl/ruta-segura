from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

ModalityType = Literal[
    "raponazo",
    "atraco_armado",
    "cosquilleo",
    "hurto_moto",
    "hurto_bici",
    "zona_sospechosa",
]

TransportModeType = Literal["peaton", "bici", "moto", "carro", "todos"]


class LiveReportCreate(BaseModel):
    modality: ModalityType
    transport_mode: TransportModeType = "todos"
    severity: int = Field(default=2, ge=1, le=3)
    description: str | None = Field(default=None, max_length=240)
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)
    # Coordenadas GPS reales del dispositivo para validar proximidad (no se publican)
    reporter_lat: float | None = Field(default=None, ge=-90, le=90)
    reporter_lng: float | None = Field(default=None, ge=-180, le=180)


class LiveReportConfirm(BaseModel):
    still_present: bool
    voter_lat: float | None = Field(default=None, ge=-90, le=90)
    voter_lng: float | None = Field(default=None, ge=-180, le=180)


class LiveReportPublic(BaseModel):
    """
    Respuesta pública 100% anónima: nunca incluye identidad del reportante.
    """

    id: UUID
    modality: str
    transport_mode: str
    severity: int
    description: str | None = None
    lat: float
    lng: float
    trust_score: float
    confirmations_yes: int
    confirmations_no: int
    is_active: bool
    distance_m: float | None = None
    created_at: datetime
    expires_at: datetime
