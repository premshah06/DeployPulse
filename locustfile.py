"""
Load test: simulates 500 concurrent CI/CD pipelines + 50 dashboard viewers.

Run with:
    locust -f locustfile.py --headless -u 500 -r 50 --run-time 60s --host http://localhost:8000

Interpreting results:
  - RPS > 400 with < 1% error rate = passing
  - Median response < 50ms for GET endpoints = passing
  - Median response < 100ms for POST /webhook = passing
"""

import random
import uuid
from locust import HttpUser, task, between, events


SERVICES = ["api-gateway", "auth-service", "payment-service", "notification-service", "data-pipeline"]
ENVIRONMENTS = ["production", "staging", "development"]
VERSIONS = ["1.0.0", "1.0.1", "1.1.0", "2.0.0-rc1"]


class CIPipelineUser(HttpUser):
    """Simulates a CI/CD pipeline: start → progress → complete/fail."""

    wait_time = between(1, 3)

    def on_start(self):
        self.deployment_id = None
        self.service = random.choice(SERVICES)
        self.version = random.choice(VERSIONS)
        self.environment = random.choices(ENVIRONMENTS, weights=[0.2, 0.4, 0.4])[0]
        self.instance_count = random.choice([1, 2, 3, 5, 10])
        self._start_deployment()

    def _start_deployment(self):
        self.deployment_id = str(uuid.uuid4())
        self.progress_step = 0

        with self.client.post(
            "/webhook/deployment",
            json={
                "deployment_id": self.deployment_id,
                "service_name": self.service,
                "version": self.version,
                "environment": self.environment,
                "event_type": "deployment.started",
                "instance_count": self.instance_count,
                "instances_updated": 0,
                "triggered_by": "locust-load-test",
            },
            catch_response=True,
            name="POST /webhook/deployment [started]",
        ) as resp:
            if resp.status_code != 202:
                resp.failure(f"Expected 202, got {resp.status_code}")

    @task(5)
    def send_progress(self):
        if not self.deployment_id:
            self._start_deployment()
            return

        self.progress_step = min(self.progress_step + 1, self.instance_count)

        with self.client.post(
            "/webhook/deployment",
            json={
                "deployment_id": self.deployment_id,
                "service_name": self.service,
                "version": self.version,
                "environment": self.environment,
                "event_type": "deployment.progress",
                "instance_count": self.instance_count,
                "instances_updated": self.progress_step,
            },
            catch_response=True,
            name="POST /webhook/deployment [progress]",
        ) as resp:
            if resp.status_code != 202:
                resp.failure(f"Expected 202, got {resp.status_code}")

        if self.progress_step >= self.instance_count:
            self._complete_deployment()

    def _complete_deployment(self):
        will_fail = random.random() < 0.1
        event_type = "deployment.failed" if will_fail else "deployment.completed"

        with self.client.post(
            "/webhook/deployment",
            json={
                "deployment_id": self.deployment_id,
                "service_name": self.service,
                "version": self.version,
                "environment": self.environment,
                "event_type": event_type,
                "instance_count": self.instance_count,
                "instances_updated": self.instance_count,
            },
            catch_response=True,
            name=f"POST /webhook/deployment [{event_type.split('.')[1]}]",
        ) as resp:
            if resp.status_code != 202:
                resp.failure(f"Expected 202, got {resp.status_code}")

        # Start a new deployment after completing
        self.deployment_id = None


class DashboardUser(HttpUser):
    """Simulates engineers watching the dashboard — polling summary + deployment list."""

    wait_time = between(2, 5)

    @task(3)
    def poll_summary(self):
        self.client.get("/api/metrics/summary", name="GET /api/metrics/summary")

    @task(2)
    def poll_deployments(self):
        self.client.get(
            "/api/deployments?limit=20",
            name="GET /api/deployments",
        )

    @task(1)
    def poll_alerts(self):
        self.client.get("/api/alerts?limit=10", name="GET /api/alerts")
