from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.db.postgres import get_db
from backend.api.db.redis import get_redis, get_service_latest, get_deployment_state
from backend.api.models.service import ServiceORM, ServiceCreate, ServiceResponse, ServiceHealthResponse
from backend.api.models.deployment import DeploymentORM

import redis.asyncio as aioredis

router = APIRouter()


@router.get("/api/services", response_model=list[ServiceResponse])
async def list_services(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ServiceORM).order_by(ServiceORM.name))
    services = result.scalars().all()
    return [ServiceResponse.model_validate(s) for s in services]


@router.post("/api/services", response_model=ServiceResponse, status_code=201)
async def create_service(
    payload: ServiceCreate,
    db: AsyncSession = Depends(get_db),
):
    existing = await db.execute(select(ServiceORM).where(ServiceORM.name == payload.name))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail=f"Service '{payload.name}' already exists")

    service = ServiceORM(name=payload.name, repo_url=payload.repo_url)
    db.add(service)
    await db.commit()
    await db.refresh(service)
    return ServiceResponse.model_validate(service)


@router.get("/api/services/{service_id}/health", response_model=ServiceHealthResponse)
async def service_health(
    service_id: str,
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis),
):
    result = await db.execute(select(ServiceORM).where(ServiceORM.id == service_id))
    service = result.scalar_one_or_none()
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")

    latest_deployment_id = await get_service_latest(redis, service_id)
    health = ServiceHealthResponse(service_id=service_id, service_name=service.name)

    if latest_deployment_id:
        state = await get_deployment_state(redis, latest_deployment_id)
        if state:
            health.latest_deployment_id = latest_deployment_id
            health.latest_status = state.get("status")
            health.latest_version = state.get("version")
            health.latest_environment = state.get("environment")
            started_at = state.get("started_at")
            if started_at:
                from datetime import datetime
                health.last_deployed_at = datetime.fromisoformat(started_at.replace("Z", "+00:00"))
        else:
            # Fall back to database
            dep_result = await db.execute(
                select(DeploymentORM)
                .where(DeploymentORM.service_id == service_id)
                .order_by(desc(DeploymentORM.started_at))
                .limit(1)
            )
            dep = dep_result.scalar_one_or_none()
            if dep:
                health.latest_deployment_id = dep.id
                health.latest_status = dep.status
                health.latest_version = dep.version
                health.latest_environment = dep.environment
                health.last_deployed_at = dep.started_at

    return health
