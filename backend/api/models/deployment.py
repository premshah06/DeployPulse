import uuid
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field
from sqlalchemy import String, Integer, Float, DateTime, ForeignKey, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api.db.postgres import Base


class DeploymentStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"
    CANCELLED = "cancelled"


class DeploymentEnvironment(str, Enum):
    PRODUCTION = "production"
    STAGING = "staging"
    DEVELOPMENT = "development"


class KafkaEventType(str, Enum):
    STARTED = "deployment.started"
    PROGRESS = "deployment.progress"
    COMPLETED = "deployment.completed"
    FAILED = "deployment.failed"
    ROLLED_BACK = "deployment.rolled_back"


# SQLAlchemy ORM models

class DeploymentORM(Base):
    __tablename__ = "deployments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    service_id: Mapped[str] = mapped_column(String(36), ForeignKey("services.id"), nullable=False)
    version: Mapped[str] = mapped_column(String(128), nullable=False)
    environment: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default=DeploymentStatus.PENDING)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    triggered_by: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    duration_seconds: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    instance_count: Mapped[int] = mapped_column(Integer, default=1)
    instances_updated: Mapped[int] = mapped_column(Integer, default=0)

    service: Mapped["ServiceORM"] = relationship("ServiceORM", back_populates="deployments")  # type: ignore[name-defined]
    events: Mapped[list["DeploymentEventORM"]] = relationship(
        "DeploymentEventORM", back_populates="deployment", cascade="all, delete-orphan"
    )
    alerts: Mapped[list["AlertORM"]] = relationship(
        "AlertORM", back_populates="deployment", cascade="all, delete-orphan"
    )


class DeploymentEventORM(Base):
    __tablename__ = "deployment_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    deployment_id: Mapped[str] = mapped_column(String(36), ForeignKey("deployments.id"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    payload: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())

    deployment: Mapped[DeploymentORM] = relationship("DeploymentORM", back_populates="events")


# Pydantic schemas

class KafkaDeploymentEvent(BaseModel):
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    deployment_id: str
    service_name: str
    version: str
    environment: DeploymentEnvironment
    event_type: KafkaEventType
    instance_count: int
    instances_updated: int
    timestamp: str
    metadata: dict = Field(default_factory=dict)


class DeploymentCreate(BaseModel):
    service_name: str
    version: str
    environment: DeploymentEnvironment
    triggered_by: Optional[str] = None
    instance_count: int = 1


class DeploymentResponse(BaseModel):
    id: str
    service_id: str
    service_name: Optional[str] = None
    version: str
    environment: str
    status: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    triggered_by: Optional[str] = None
    duration_seconds: Optional[float] = None
    instance_count: int
    instances_updated: int

    class Config:
        from_attributes = True


class DeploymentEventResponse(BaseModel):
    id: str
    deployment_id: str
    event_type: str
    payload: Optional[str] = None
    timestamp: datetime

    class Config:
        from_attributes = True


class DeploymentDetailResponse(DeploymentResponse):
    events: list[DeploymentEventResponse] = []


class WebhookEvent(BaseModel):
    """Incoming webhook from CI/CD system."""
    deployment_id: Optional[str] = None
    service_name: str
    version: str
    environment: DeploymentEnvironment
    event_type: KafkaEventType
    instance_count: int = 1
    instances_updated: int = 0
    triggered_by: Optional[str] = None
    metadata: dict = Field(default_factory=dict)
