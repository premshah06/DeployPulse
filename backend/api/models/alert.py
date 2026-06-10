import uuid
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel
from sqlalchemy import String, DateTime, Text, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api.db.postgres import Base


class AlertSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AlertType(str, Enum):
    ANOMALY = "anomaly"
    FAILURE = "failure"
    ROLLBACK = "rollback"
    DURATION = "duration"
    ERROR_RATE = "error_rate"


class AlertORM(Base):
    __tablename__ = "alerts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    deployment_id: Mapped[str] = mapped_column(String(36), ForeignKey("deployments.id"), nullable=False)
    alert_type: Mapped[str] = mapped_column(String(64), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(32), nullable=False, default=AlertSeverity.MEDIUM)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())

    deployment: Mapped["DeploymentORM"] = relationship("DeploymentORM", back_populates="alerts")  # type: ignore[name-defined]


class AlertResponse(BaseModel):
    id: str
    deployment_id: str
    alert_type: str
    message: str
    severity: str
    created_at: datetime

    class Config:
        from_attributes = True
