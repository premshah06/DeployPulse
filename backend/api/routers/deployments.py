import json
import uuid
from datetime import datetime, date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, desc, and_
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.db.postgres import get_db
from backend.api.db.redis import get_redis, get_deployment_state
from backend.api.models.deployment import (
    DeploymentORM,
    DeploymentEventORM,
    DeploymentResponse,
    DeploymentDetailResponse,
    DeploymentEventResponse,
    WebhookEvent,
    KafkaEventType,
    DeploymentStatus,
)
from backend.api.models.service import ServiceORM
from backend.config import get_settings

import redis.asyncio as aioredis

router = APIRouter()
settings = get_settings()


async def get_kafka_producer():
    """Lazy Kafka producer — only fails if Kafka is unreachable."""
    try:
        from aiokafka import AIOKafkaProducer
        producer = AIOKafkaProducer(
            bootstrap_servers=settings.kafka_bootstrap_servers,
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        )
        await producer.start()
        return producer
    except Exception:
        return None


@router.post("/webhook/deployment", status_code=202)
async def receive_webhook(
    event: WebhookEvent,
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis),
):
    """Receive CI/CD deployment event and publish to Kafka."""
    deployment_id = event.deployment_id or str(uuid.uuid4())

    kafka_payload = {
        "event_id": str(uuid.uuid4()),
        "deployment_id": deployment_id,
        "service_name": event.service_name,
        "version": event.version,
        "environment": event.environment.value,
        "event_type": event.event_type.value,
        "instance_count": event.instance_count,
        "instances_updated": event.instances_updated,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "metadata": event.metadata,
    }

    producer = await get_kafka_producer()
    if producer:
        try:
            await producer.send_and_wait(settings.kafka_topic_deployments, kafka_payload)
        finally:
            await producer.stop()

    return {"deployment_id": deployment_id, "accepted": True}


@router.get("/api/deployments", response_model=list[DeploymentResponse])
async def list_deployments(
    service_id: Optional[str] = Query(None),
    environment: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    from_date: Optional[date] = Query(None),
    to_date: Optional[date] = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
    db: AsyncSession = Depends(get_db),
):
    filters = []
    if service_id:
        filters.append(DeploymentORM.service_id == service_id)
    if environment:
        filters.append(DeploymentORM.environment == environment)
    if status:
        filters.append(DeploymentORM.status == status)
    if from_date:
        filters.append(DeploymentORM.started_at >= datetime.combine(from_date, datetime.min.time()))
    if to_date:
        filters.append(DeploymentORM.started_at <= datetime.combine(to_date, datetime.max.time()))

    stmt = (
        select(DeploymentORM, ServiceORM.name.label("service_name"))
        .join(ServiceORM, DeploymentORM.service_id == ServiceORM.id)
        .where(and_(*filters) if filters else True)
        .order_by(desc(DeploymentORM.started_at))
        .limit(limit)
        .offset(offset)
    )
    result = await db.execute(stmt)
    rows = result.all()

    deployments = []
    for row in rows:
        d = row[0]
        resp = DeploymentResponse.model_validate(d)
        resp.service_name = row[1]
        deployments.append(resp)
    return deployments


@router.get("/api/deployments/{deployment_id}", response_model=DeploymentDetailResponse)
async def get_deployment(
    deployment_id: str,
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(DeploymentORM)
        .options(selectinload(DeploymentORM.events))
        .where(DeploymentORM.id == deployment_id)
    )
    result = await db.execute(stmt)
    deployment = result.scalar_one_or_none()

    if deployment is None:
        raise HTTPException(status_code=404, detail="Deployment not found")

    resp = DeploymentDetailResponse.model_validate(deployment)
    resp.events = [DeploymentEventResponse.model_validate(e) for e in deployment.events]

    # Enrich with service name
    svc_result = await db.execute(select(ServiceORM).where(ServiceORM.id == deployment.service_id))
    svc = svc_result.scalar_one_or_none()
    if svc:
        resp.service_name = svc.name

    return resp
