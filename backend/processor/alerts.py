import logging
from typing import Optional

import httpx

from backend.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


async def send_slack_alert(
    deployment_id: str,
    service_name: str,
    message: str,
    severity: str,
    alert_type: str,
) -> bool:
    """Send alert to Slack webhook. Returns True if sent successfully."""
    webhook_url = settings.slack_webhook_url
    if not webhook_url:
        return False

    color_map = {
        "critical": "#f74f4f",
        "high": "#f74f4f",
        "medium": "#f79c4f",
        "low": "#4f8ef7",
    }

    payload = {
        "attachments": [
            {
                "color": color_map.get(severity, "#8892a4"),
                "title": f"DeployPulse Alert: {alert_type.upper()} [{severity.upper()}]",
                "text": message,
                "fields": [
                    {"title": "Service", "value": service_name, "short": True},
                    {"title": "Deployment ID", "value": deployment_id[:8], "short": True},
                    {"title": "Severity", "value": severity, "short": True},
                ],
                "footer": "DeployPulse",
            }
        ]
    }

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(webhook_url, json=payload)
            return resp.status_code == 200
    except Exception as e:
        logger.error("Failed to send Slack alert: %s", e)
        return False
