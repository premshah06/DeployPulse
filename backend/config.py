import os
from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # PostgreSQL
    database_url: str = "postgresql+asyncpg://deploypulse:deploypulse@postgres:5432/deploypulse"
    database_url_sync: str = "postgresql://deploypulse:deploypulse@postgres:5432/deploypulse"

    # Redis
    redis_url: str = "redis://redis:6379/0"

    # Kafka
    kafka_bootstrap_servers: str = "kafka:9092"
    kafka_topic_deployments: str = "deployment-events"
    kafka_consumer_group: str = "deploypulse-processor"

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: list[str] = ["http://localhost:3000", "http://frontend:3000"]

    # Anomaly detection
    anomaly_model_path: str = "/app/models/anomaly_model.onnx"
    anomaly_threshold: float = 0.0  # IsolationForest: negative = anomaly

    # Alerts
    slack_webhook_url: str = ""

    # Environment
    environment: str = "development"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
