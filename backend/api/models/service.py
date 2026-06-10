import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel
from sqlalchemy import String, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.api.db.postgres import Base


class ServiceORM(Base):
    __tablename__ = "services"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    repo_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())

    deployments: Mapped[list["DeploymentORM"]] = relationship(  # type: ignore[name-defined]
        "DeploymentORM", back_populates="service", cascade="all, delete-orphan"
    )


class ServiceCreate(BaseModel):
    name: str
    repo_url: Optional[str] = None


class ServiceResponse(BaseModel):
    id: str
    name: str
    repo_url: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ServiceHealthResponse(BaseModel):
    service_id: str
    service_name: str
    latest_deployment_id: Optional[str] = None
    latest_status: Optional[str] = None
    latest_version: Optional[str] = None
    latest_environment: Optional[str] = None
    last_deployed_at: Optional[datetime] = None
