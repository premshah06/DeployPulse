import asyncio
import json
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

import socketio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import Counter, Gauge, Histogram, make_asgi_app
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy import select, func, and_

from backend.api.db.postgres import create_tables, AsyncSessionLocal
from backend.api.db.redis import get_redis, get_global_stats
from backend.api.models.deployment import DeploymentORM, DeploymentStatus, KafkaEventType
from backend.api.models.alert import AlertORM
from backend.api.routers import deployments, services, alerts
from backend.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Prometheus custom metrics
deployment_events_total = Counter(
    "deployment_events_total",
    "Total deployment events received",
    ["event_type", "environment"],
)
active_deployments_gauge = Gauge(
    "active_deployments",
    "Currently running deployments",
    ["environment"],
)
anomaly_detections_total = Counter(
    "anomaly_detections_total",
    "Total anomaly detections",
    ["severity"],
)
kafka_consumer_lag_gauge = Gauge(
    "kafka_consumer_lag",
    "Kafka consumer lag in messages",
)
deployment_duration_histogram = Histogram(
    "deployment_duration_seconds",
    "Deployment duration distribution",
    buckets=[30, 60, 120, 300, 600, 1800],
)


# Socket.io for real-time dashboard updates
sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins="*",
    logger=False,
    engineio_logger=False,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_tables()
    logger.info("Database tables created/verified")

    # Background task: push live deployment state to Socket.io clients
    task = asyncio.create_task(broadcast_live_deployments())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


app = FastAPI(
    title="DeployPulse API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Prometheus metrics at /metrics (separate ASGI app — avoids FastAPI auth middleware)
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

# Instrument FastAPI routes automatically
Instrumentator().instrument(app).expose(app, endpoint="/metrics/fastapi", include_in_schema=False)

# Include routers
app.include_router(deployments.router)
app.include_router(services.router)
app.include_router(alerts.router)


@app.get("/api/metrics/summary")
async def metrics_summary():
    """Dashboard summary: today's deploys, in-progress, failures, avg duration."""
    redis = await get_redis()
    global_stats = await get_global_stats(redis)

    async with AsyncSessionLocal() as session:
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        week_ago = datetime.utcnow() - timedelta(days=7)

        # Today's total
        total_today = await session.execute(
            select(func.count(DeploymentORM.id)).where(DeploymentORM.started_at >= today_start)
        )

        # Currently in-progress
        in_progress = await session.execute(
            select(func.count(DeploymentORM.id)).where(
                DeploymentORM.status == DeploymentStatus.RUNNING.value
            )
        )

        # Failures in last 24h
        failures_24h = await session.execute(
            select(func.count(DeploymentORM.id)).where(
                and_(
                    DeploymentORM.status == DeploymentStatus.FAILED.value,
                    DeploymentORM.started_at >= datetime.utcnow() - timedelta(hours=24),
                )
            )
        )

        # Average duration last 7 days
        avg_duration = await session.execute(
            select(func.avg(DeploymentORM.duration_seconds)).where(
                and_(
                    DeploymentORM.duration_seconds.isnot(None),
                    DeploymentORM.started_at >= week_ago,
                )
            )
        )

        # Active deployments per environment (for gauge update)
        env_counts = await session.execute(
            select(DeploymentORM.environment, func.count(DeploymentORM.id))
            .where(DeploymentORM.status == DeploymentStatus.RUNNING.value)
            .group_by(DeploymentORM.environment)
        )
        for env, count in env_counts.all():
            active_deployments_gauge.labels(environment=env).set(count)

        return {
            "total_today": total_today.scalar() or 0,
            "in_progress": in_progress.scalar() or 0,
            "failures_24h": failures_24h.scalar() or 0,
            "avg_duration_7d": round(avg_duration.scalar() or 0, 1),
            "global_stats": global_stats,
        }


@app.get("/healthz")
async def health():
    return {"status": "ok"}


LIVE_LINGER_SECONDS = 10  # keep completed deployments in the live feed briefly


def _is_live(state: dict, now: datetime) -> bool:
    """Active deployments, plus terminal ones for LIVE_LINGER_SECONDS after
    completion so the dashboard can animate the final status before exit."""
    if state.get("status") in ("pending", "running"):
        return True
    completed_at = state.get("completed_at")
    if not completed_at:
        return False
    try:
        completed = datetime.fromisoformat(completed_at)
    except ValueError:
        return False
    if completed.tzinfo is None:
        completed = completed.replace(tzinfo=timezone.utc)
    return now - completed <= timedelta(seconds=LIVE_LINGER_SECONDS)


async def broadcast_live_deployments():
    """Poll Redis for active deployments and push to Socket.io every 2 seconds."""
    while True:
        try:
            redis = await get_redis()
            keys = await redis.keys("deploy:live:*")
            now = datetime.now(timezone.utc)
            live_deployments = []
            for key in keys:
                data = await redis.get(key)
                if data:
                    state = json.loads(data)
                    if _is_live(state, now):
                        live_deployments.append(state)

            await sio.emit("live_deployments", {"deployments": live_deployments})
        except Exception as e:
            logger.error("Broadcast error: %s", e)
        await asyncio.sleep(2)


# Socket.io event handlers
@sio.on("connect")
async def handle_connect(sid, environ):
    logger.info("Socket.io client connected: %s", sid)


@sio.on("disconnect")
async def handle_disconnect(sid):
    logger.info("Socket.io client disconnected: %s", sid)


# Mount Socket.io on the same ASGI app
socket_app = socketio.ASGIApp(sio, other_asgi_app=app)

# Expose socket_app as the entry point for uvicorn
# uvicorn backend.api.main:socket_app
