"""
Generates realistic historical deployment data for demos.

Usage:
    python scripts/seed_demo_data.py

Connects directly to PostgreSQL and seeds:
  - 5 services
  - ~500 deployments per service spanning the last 30 days
  - Realistic status distribution (85% success, 10% failed, 5% rolled_back)
  - Duration distributions that match service profiles
"""

import asyncio
import random
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.api.db.postgres import Base
from backend.api.models.deployment import DeploymentORM, DeploymentEventORM, DeploymentStatus
from backend.api.models.service import ServiceORM
from backend.config import get_settings

settings = get_settings()

SERVICES = [
    {"name": "api-gateway", "repo_url": "https://github.com/example/api-gateway", "mean_dur": 120, "std_dur": 20},
    {"name": "auth-service", "repo_url": "https://github.com/example/auth-service", "mean_dur": 90, "std_dur": 15},
    {"name": "payment-service", "repo_url": "https://github.com/example/payment-service", "mean_dur": 180, "std_dur": 30},
    {"name": "notification-service", "repo_url": "https://github.com/example/notification-service", "mean_dur": 60, "std_dur": 10},
    {"name": "data-pipeline", "repo_url": "https://github.com/example/data-pipeline", "mean_dur": 300, "std_dur": 60},
]

ENVIRONMENTS = ["production", "staging", "development"]
ENV_WEIGHTS = [0.15, 0.35, 0.5]
TRIGGERED_BY = ["github-actions", "jenkins", "manual", "auto-deploy", "scheduled"]


async def seed(session: AsyncSession, records_per_service: int = 500):
    rng = random.Random(42)
    now = datetime.now(timezone.utc)

    for svc_data in SERVICES:
        # Upsert service
        from sqlalchemy import select
        existing = await session.execute(
            select(ServiceORM).where(ServiceORM.name == svc_data["name"])
        )
        service = existing.scalar_one_or_none()
        if service is None:
            service = ServiceORM(
                id=str(uuid.uuid4()),
                name=svc_data["name"],
                repo_url=svc_data["repo_url"],
            )
            session.add(service)
            await session.flush()

        print(f"Seeding {records_per_service} deployments for {svc_data['name']}...")

        for i in range(records_per_service):
            # Random start time in last 30 days
            offset_hours = rng.uniform(0, 30 * 24)
            started_at = now - timedelta(hours=offset_hours)

            duration = max(10, rng.gauss(svc_data["mean_dur"], svc_data["std_dur"]))
            # Inject anomalies: ~5%
            if rng.random() < 0.05:
                duration *= rng.uniform(3, 6)

            environment = rng.choices(ENVIRONMENTS, weights=ENV_WEIGHTS)[0]
            instance_count = rng.choice([1, 2, 3, 5, 10])
            version_minor = rng.randint(0, 20)
            version = f"1.{version_minor}.{rng.randint(0, 5)}"

            # Status distribution
            rand = rng.random()
            if rand < 0.85:
                status = DeploymentStatus.SUCCESS.value
            elif rand < 0.95:
                status = DeploymentStatus.FAILED.value
            else:
                status = DeploymentStatus.ROLLED_BACK.value

            completed_at = started_at + timedelta(seconds=duration)

            dep = DeploymentORM(
                id=str(uuid.uuid4()),
                service_id=service.id,
                version=version,
                environment=environment,
                status=status,
                started_at=started_at,
                completed_at=completed_at,
                triggered_by=rng.choice(TRIGGERED_BY),
                duration_seconds=round(duration, 1),
                instance_count=instance_count,
                instances_updated=instance_count if status == DeploymentStatus.SUCCESS.value else rng.randint(0, instance_count),
            )
            session.add(dep)

        await session.commit()

    print(f"Seeding complete: {len(SERVICES) * records_per_service} deployments created.")


async def main():
    engine = create_async_engine(settings.database_url, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with Session() as session:
        await seed(session)

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
