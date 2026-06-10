import asyncio
import json
import logging
import uuid
from datetime import datetime, timezone

from aiokafka import AIOKafkaConsumer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from backend.config import get_settings
from backend.api.models.deployment import (
    DeploymentORM,
    DeploymentEventORM,
    DeploymentStatus,
    KafkaEventType,
    KafkaDeploymentEvent,
)
from backend.api.models.service import ServiceORM
from backend.api.models.alert import AlertORM, AlertType, AlertSeverity
from backend.api.db.redis import (
    get_redis,
    set_deployment_state,
    get_deployment_state,
    set_service_latest,
    increment_global_counter,
)
from backend.processor.state_machine import DeploymentStateMachine
from backend.processor import anomaly
from backend.processor.alerts import send_slack_alert

logger = logging.getLogger(__name__)
settings = get_settings()

engine = create_async_engine(settings.database_url, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

# Map Kafka event types to deployment state transitions
EVENT_TO_STATUS = {
    KafkaEventType.STARTED: DeploymentStatus.RUNNING,
    KafkaEventType.COMPLETED: DeploymentStatus.SUCCESS,
    KafkaEventType.FAILED: DeploymentStatus.FAILED,
    KafkaEventType.ROLLED_BACK: DeploymentStatus.ROLLED_BACK,
}


async def get_or_create_service(session: AsyncSession, name: str) -> ServiceORM:
    result = await session.execute(select(ServiceORM).where(ServiceORM.name == name))
    service = result.scalar_one_or_none()
    if service is None:
        service = ServiceORM(id=str(uuid.uuid4()), name=name)
        session.add(service)
        await session.flush()
    return service


async def process_event(event: KafkaDeploymentEvent) -> None:
    redis = await get_redis()

    async with AsyncSessionLocal() as session:
        # Resolve or create the deployment record
        result = await session.execute(
            select(DeploymentORM).where(DeploymentORM.id == event.deployment_id)
        )
        deployment = result.scalar_one_or_none()

        if deployment is None and event.event_type == KafkaEventType.STARTED:
            service = await get_or_create_service(session, event.service_name)
            deployment = DeploymentORM(
                id=event.deployment_id,
                service_id=service.id,
                version=event.version,
                environment=event.environment.value,
                status=DeploymentStatus.PENDING.value,
                instance_count=event.instance_count,
                instances_updated=0,
            )
            session.add(deployment)
            await session.flush()
            await increment_global_counter(redis, "total_deployments")
        elif deployment is None:
            logger.warning("Received event for unknown deployment %s", event.deployment_id)
            return

        # Record the raw event
        db_event = DeploymentEventORM(
            deployment_id=event.deployment_id,
            event_type=event.event_type.value,
            payload=json.dumps(event.metadata),
        )
        session.add(db_event)

        # Update progress fields
        deployment.instances_updated = event.instances_updated

        # Apply state transition if applicable
        new_status = EVENT_TO_STATUS.get(event.event_type)
        if new_status:
            sm = DeploymentStateMachine(DeploymentStatus(deployment.status))
            if sm.can_transition(new_status):
                sm.transition(new_status)
                deployment.status = sm.status.value

                if sm.is_terminal:
                    now = datetime.now(timezone.utc)
                    deployment.completed_at = now
                    if deployment.started_at:
                        started = deployment.started_at
                        if started.tzinfo is None:
                            started = started.replace(tzinfo=timezone.utc)
                        deployment.duration_seconds = (now - started).total_seconds()

                    await increment_global_counter(redis, f"status_{sm.status.value}")

                    # Anomaly detection on terminal success events
                    if sm.status == DeploymentStatus.SUCCESS and deployment.duration_seconds:
                        score, is_anomaly = anomaly.score_deployment(
                            deployment.duration_seconds,
                            deployment.started_at,
                        )
                        if is_anomaly:
                            severity = anomaly.severity_from_score(score)
                            alert = AlertORM(
                                deployment_id=deployment.id,
                                alert_type=AlertType.ANOMALY.value,
                                message=(
                                    f"Anomalous deployment duration: {deployment.duration_seconds:.0f}s "
                                    f"(score: {score:.3f})"
                                ),
                                severity=severity,
                            )
                            session.add(alert)
                            await increment_global_counter(redis, "anomalies_detected")
                            await send_slack_alert(
                                deployment.id,
                                event.service_name,
                                alert.message,
                                severity,
                                AlertType.ANOMALY.value,
                            )

                    if sm.status == DeploymentStatus.FAILED:
                        alert = AlertORM(
                            deployment_id=deployment.id,
                            alert_type=AlertType.FAILURE.value,
                            message=f"Deployment {deployment.id[:8]} failed for {event.service_name} v{event.version}",
                            severity=AlertSeverity.HIGH.value,
                        )
                        session.add(alert)
                        await send_slack_alert(
                            deployment.id,
                            event.service_name,
                            alert.message,
                            AlertSeverity.HIGH.value,
                            AlertType.FAILURE.value,
                        )

        await session.commit()

        # Update Redis live state
        service_result = await session.execute(
            select(ServiceORM).where(ServiceORM.id == deployment.service_id)
        )
        service = service_result.scalar_one_or_none()
        service_name = service.name if service else event.service_name

        state = {
            "id": deployment.id,
            "service_name": service_name,
            "version": deployment.version,
            "environment": deployment.environment,
            "status": deployment.status,
            "started_at": deployment.started_at.isoformat() if deployment.started_at else None,
            "completed_at": deployment.completed_at.isoformat() if deployment.completed_at else None,
            "duration_seconds": deployment.duration_seconds,
            "instance_count": deployment.instance_count,
            "instances_updated": deployment.instances_updated,
        }
        await set_deployment_state(redis, deployment.id, state)
        await set_service_latest(redis, deployment.service_id, deployment.id)


async def run_consumer() -> None:
    anomaly.load_model(settings.anomaly_model_path)

    consumer = AIOKafkaConsumer(
        settings.kafka_topic_deployments,
        bootstrap_servers=settings.kafka_bootstrap_servers,
        group_id=settings.kafka_consumer_group,
        value_deserializer=lambda m: json.loads(m.decode("utf-8")),
        auto_offset_reset="earliest",
    )

    await consumer.start()
    logger.info("Kafka consumer started — topic: %s", settings.kafka_topic_deployments)

    try:
        async for msg in consumer:
            try:
                event = KafkaDeploymentEvent(**msg.value)
                await process_event(event)
            except Exception as e:
                logger.error("Failed to process event: %s | error: %s", msg.value, e)
    finally:
        await consumer.stop()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_consumer())
