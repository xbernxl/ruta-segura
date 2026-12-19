import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class User(Base):
    """
    Identidad anónima por dispositivo para calcular reputación y prevenir
    abusos. Nunca se expone en las respuestas públicas de la API.
    """

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    device_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    reputation_score: Mapped[float] = mapped_column(Numeric(4, 2), nullable=False, default=1.00)
    total_reports: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    verified_reports: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
