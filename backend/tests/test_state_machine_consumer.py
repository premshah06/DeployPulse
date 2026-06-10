"""
Integration tests: Kafka events update Redis state and PostgreSQL correctly.
Uses in-memory SQLite and mocked Redis.
"""

import json
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from backend.api.db.postgres import Base
from backend.api.models.deployment import DeploymentORM, DeploymentStatus
from backend.api.models.service import ServiceORM
from backend.processor import state_machine


TEST_DB = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture
async def session():
    engine = create_async_engine(TEST_DB, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as s:
        yield s
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


class TestConsumerStateUpdates:
    @pytest.mark.asyncio
    async def test_started_event_creates_deployment(self, session: AsyncSession):
        from backend.processor.consumer import get_or_create_service, process_event
        from backend.api.models.deployment import KafkaDeploymentEvent, KafkaEventType, DeploymentEnvironment

        mock_redis = MagicMock()
        mock_redis.set = AsyncMock(return_value=True)
        mock_redis.get = AsyncMock(return_value=None)
        mock_redis.hgetall = AsyncMock(return_value={})
        mock_redis.hincrby = AsyncMock(return_value=1)

        dep_id = str(uuid.uuid4())
        event = KafkaDeploymentEvent(
            deployment_id=dep_id,
            service_name="test-svc",
            version="1.0.0",
            environment=DeploymentEnvironment.STAGING,
            event_type=KafkaEventType.STARTED,
            instance_count=3,
            instances_updated=0,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

        # Patch the DB session factory and Redis
        with (
            patch("backend.processor.consumer.AsyncSessionLocal") as mock_session_factory,
            patch("backend.processor.consumer.get_redis", return_value=AsyncMock(return_value=mock_redis)),
        ):
            mock_session_factory.return_value.__aenter__ = AsyncMock(return_value=session)
            mock_session_factory.return_value.__aexit__ = AsyncMock(return_value=False)
            await process_event(event)

        # Verify deployment was persisted
        result = await session.execute(select(DeploymentORM).where(DeploymentORM.id == dep_id))
        deployment = result.scalar_one_or_none()
        assert deployment is not None
        assert deployment.status == DeploymentStatus.RUNNING.value
        assert deployment.instance_count == 3

    @pytest.mark.asyncio
    async def test_completed_event_marks_success(self, session: AsyncSession):
        """Pre-seed a RUNNING deployment and send a completed event."""
        from backend.processor.consumer import process_event
        from backend.api.models.deployment import KafkaDeploymentEvent, KafkaEventType, DeploymentEnvironment

        # Seed service + deployment
        service = ServiceORM(id=str(uuid.uuid4()), name="complete-svc")
        session.add(service)
        dep_id = str(uuid.uuid4())
        dep = DeploymentORM(
            id=dep_id,
            service_id=service.id,
            version="2.0.0",
            environment="staging",
            status=DeploymentStatus.RUNNING.value,
            instance_count=2,
            instances_updated=2,
        )
        session.add(dep)
        await session.commit()

        mock_redis = MagicMock()
        mock_redis.set = AsyncMock(return_value=True)
        mock_redis.get = AsyncMock(return_value=None)
        mock_redis.hgetall = AsyncMock(return_value={})
        mock_redis.hincrby = AsyncMock(return_value=1)

        event = KafkaDeploymentEvent(
            deployment_id=dep_id,
            service_name="complete-svc",
            version="2.0.0",
            environment=DeploymentEnvironment.STAGING,
            event_type=KafkaEventType.COMPLETED,
            instance_count=2,
            instances_updated=2,
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

        with (
            patch("backend.processor.consumer.AsyncSessionLocal") as mock_session_factory,
            patch("backend.processor.consumer.get_redis", return_value=AsyncMock(return_value=mock_redis)),
            patch("backend.processor.anomaly.score_deployment", return_value=(0.1, False)),
        ):
            mock_session_factory.return_value.__aenter__ = AsyncMock(return_value=session)
            mock_session_factory.return_value.__aexit__ = AsyncMock(return_value=False)
            await process_event(event)

        await session.refresh(dep)
        assert dep.status == DeploymentStatus.SUCCESS.value
        assert dep.completed_at is not None
