import uuid
from datetime import datetime, timezone

from geoalchemy2 import Geography
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, SmallInteger, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class LiveReport(Base):
    __tablename__ = "live_reports"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    reporter_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    modality: Mapped[str] = mapped_column(String(40), nullable=False)
    transport_mode: Mapped[str] = mapped_column(String(20), nullable=False)
    severity: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=2)
    description: Mapped[str | None] = mapped_column(String(240), nullable=True)
    location: Mapped[object] = mapped_column(Geography(geometry_type="POINT", srid=4326), nullable=False)
    reporter_gps_distance_m: Mapped[float | None] = mapped_column(Numeric(8, 2), nullable=True)
    trust_score: Mapped[float] = mapped_column(Numeric(4, 2), nullable=False, default=0.50)
    confirmations_yes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    confirmations_no: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
