"""
Simulates CI/CD pipelines firing deployment events.
Runs continuously in Docker Compose so the dashboard has live data immediately.
"""

import asyncio
import json
import logging
import random
import uuid
from datetime import datetime, timezone

from aiokafka import AIOKafkaProducer

from backend.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

SERVICES = [
    {"name": "api-gateway", "versions": ["1.4.0", "1.4.1", "1.4.2", "1.5.0-rc1"]},
    {"name": "auth-service", "versions": ["2.1.0", "2.1.1", "2.2.0"]},
    {"name": "payment-service", "versions": ["3.0.1", "3.0.2", "3.1.0"]},
    {"name": "notification-service", "versions": ["1.0.5", "1.0.6", "1.1.0"]},
    {"name": "data-pipeline", "versions": ["4.2.0", "4.2.1", "4.3.0-beta"]},
]

ENVIRONMENTS = ["production", "staging", "development"]
ENV_WEIGHTS = [0.2, 0.4, 0.4]  # prod least frequent


def make_event(
    deployment_id: str,
    service_name: str,
    version: str,
    environment: str,
    event_type: str,
    instance_count: int,
    instances_updated: int,
    metadata: dict = None,
) -> dict:
    return {
        "event_id": str(uuid.uuid4()),
        "deployment_id": deployment_id,
        "service_name": service_name,
        "version": version,
        "environment": environment,
        "event_type": event_type,
        "instance_count": instance_count,
        "instances_updated": instances_updated,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "metadata": metadata or {},
    }


async def simulate_deployment(producer: AIOKafkaProducer, fail_rate: float = 0.1) -> None:
    """Simulate one full deployment lifecycle."""
    service = random.choice(SERVICES)
    environment = random.choices(ENVIRONMENTS, weights=ENV_WEIGHTS)[0]
    version = random.choice(service["versions"])
    deployment_id = str(uuid.uuid4())
    instance_count = random.choice([1, 2, 3, 5, 10])
    triggered_by = random.choice(["ci/github-actions", "manual", "scheduled", "auto-deploy"])

    async def send(event: dict):
        await producer.send_and_wait(
            settings.kafka_topic_deployments,
            json.dumps(event).encode("utf-8"),
        )

    # PENDING → RUNNING
    await send(make_event(
        deployment_id, service["name"], version, environment,
        "deployment.started", instance_count, 0,
        {"triggered_by": triggered_by},
    ))

    # Progress events as instances update
    total_duration = random.gauss(
        {"production": 180, "staging": 90, "development": 45}[environment],
        {"production": 40, "staging": 20, "development": 10}[environment],
    )
    total_duration = max(15, total_duration)

    progress_steps = instance_count
    step_duration = total_duration / progress_steps

    for i in range(1, progress_steps + 1):
        await asyncio.sleep(min(step_duration, 3))  # cap step delay at 3s for demo speed
        await send(make_event(
            deployment_id, service["name"], version, environment,
            "deployment.progress", instance_count, i,
        ))

    # Terminal event
    will_fail = random.random() < fail_rate
    will_rollback = not will_fail and random.random() < 0.05

    if will_fail:
        await send(make_event(
            deployment_id, service["name"], version, environment,
            "deployment.failed", instance_count, instance_count,
            {"error": "Health check failed after 3 retries"},
        ))
    elif will_rollback:
        await send(make_event(
            deployment_id, service["name"], version, environment,
            "deployment.rolled_back", instance_count, instance_count,
            {"reason": "Elevated error rate detected"},
        ))
    else:
        await send(make_event(
            deployment_id, service["name"], version, environment,
            "deployment.completed", instance_count, instance_count,
        ))

    logger.info(
        "Simulated deployment: %s %s@%s [%s]",
        "FAILED" if will_fail else "ROLLED_BACK" if will_rollback else "SUCCESS",
        service["name"], version, environment,
    )


async def run_simulator():
    await asyncio.sleep(5)  # wait for Kafka to be ready

    producer = AIOKafkaProducer(
        bootstrap_servers=settings.kafka_bootstrap_servers,
    )
    await producer.start()
    logger.info("Simulator started — producing deployment events")

    try:
        while True:
            # Run 1-3 deployments concurrently (realistic CI pipeline behavior)
            concurrency = random.randint(1, 3)
            tasks = [simulate_deployment(producer) for _ in range(concurrency)]
            await asyncio.gather(*tasks, return_exceptions=True)

            # Pause between deployment waves
            await asyncio.sleep(random.uniform(5, 15))
    finally:
        await producer.stop()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_simulator())
