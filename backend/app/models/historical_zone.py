import uuid
from datetime import datetime, timezone

from geoalchemy2 import Geography
from sqlalchemy import DateTime, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class HistoricalZone(Base):
    __tablename__ = "historical_zones"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    city: Mapped[str] = mapped_column(String(80), nullable=False, default="Bogotá")
    locality: Mapped[str] = mapped_column(String(100), nullable=False)
    neighborhood: Mapped[str | None] = mapped_column(String(120), nullable=True)
    modality: Mapped[str] = mapped_column(String(40), nullable=False)
    transport_mode: Mapped[str] = mapped_column(String(20), nullable=False, default="todos")
    time_slot: Mapped[str] = mapped_column(String(20), nullable=False)
    incident_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    risk_weight: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=1.00)
    centroid: Mapped[object] = mapped_column(Geography(geometry_type="POINT", srid=4326), nullable=False)
    radius_m: Mapped[int] = mapped_column(Integer, nullable=False, default=250)
    source: Mapped[str | None] = mapped_column(String(120), nullable=True, default="Datos Abiertos")
    period_label: Mapped[str | None] = mapped_column(String(40), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
