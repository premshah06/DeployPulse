import pytest
import pytest_asyncio
from httpx import AsyncClient


class TestHealthEndpoint:
    @pytest.mark.asyncio
    async def test_health_check(self, client: AsyncClient):
        resp = await client.get("/healthz")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}


class TestWebhookEndpoint:
    @pytest.mark.asyncio
    async def test_receive_webhook_started(self, client: AsyncClient):
        payload = {
            "service_name": "test-service",
            "version": "1.0.0",
            "environment": "staging",
            "event_type": "deployment.started",
            "instance_count": 3,
            "instances_updated": 0,
        }
        resp = await client.post("/webhook/deployment", json=payload)
        assert resp.status_code == 202
        body = resp.json()
        assert "deployment_id" in body
        assert body["accepted"] is True

    @pytest.mark.asyncio
    async def test_webhook_returns_same_deployment_id_if_provided(self, client: AsyncClient):
        import uuid
        dep_id = str(uuid.uuid4())
        payload = {
            "deployment_id": dep_id,
            "service_name": "test-service",
            "version": "1.0.1",
            "environment": "staging",
            "event_type": "deployment.started",
            "instance_count": 1,
            "instances_updated": 0,
        }
        resp = await client.post("/webhook/deployment", json=payload)
        assert resp.status_code == 202
        assert resp.json()["deployment_id"] == dep_id

    @pytest.mark.asyncio
    async def test_webhook_rejects_invalid_environment(self, client: AsyncClient):
        payload = {
            "service_name": "test-service",
            "version": "1.0.0",
            "environment": "invalid-env",
            "event_type": "deployment.started",
            "instance_count": 1,
            "instances_updated": 0,
        }
        resp = await client.post("/webhook/deployment", json=payload)
        assert resp.status_code == 422

    @pytest.mark.asyncio
    async def test_webhook_rejects_invalid_event_type(self, client: AsyncClient):
        payload = {
            "service_name": "test-service",
            "version": "1.0.0",
            "environment": "staging",
            "event_type": "deployment.exploded",
            "instance_count": 1,
            "instances_updated": 0,
        }
        resp = await client.post("/webhook/deployment", json=payload)
        assert resp.status_code == 422


class TestDeploymentsEndpoint:
    @pytest.mark.asyncio
    async def test_list_deployments_empty(self, client: AsyncClient):
        resp = await client.get("/api/deployments")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    @pytest.mark.asyncio
    async def test_list_deployments_filter_by_environment(self, client: AsyncClient):
        resp = await client.get("/api/deployments?environment=production")
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_list_deployments_filter_by_status(self, client: AsyncClient):
        resp = await client.get("/api/deployments?status=running")
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_list_deployments_pagination(self, client: AsyncClient):
        resp = await client.get("/api/deployments?limit=10&offset=0")
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_get_deployment_not_found(self, client: AsyncClient):
        resp = await client.get("/api/deployments/nonexistent-id")
        assert resp.status_code == 404


class TestServicesEndpoint:
    @pytest.mark.asyncio
    async def test_list_services_empty(self, client: AsyncClient):
        resp = await client.get("/api/services")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    @pytest.mark.asyncio
    async def test_create_service(self, client: AsyncClient):
        resp = await client.post("/api/services", json={"name": "new-service"})
        assert resp.status_code == 201
        body = resp.json()
        assert body["name"] == "new-service"
        assert "id" in body

    @pytest.mark.asyncio
    async def test_create_service_duplicate_rejected(self, client: AsyncClient):
        await client.post("/api/services", json={"name": "dup-service"})
        resp = await client.post("/api/services", json={"name": "dup-service"})
        assert resp.status_code == 409

    @pytest.mark.asyncio
    async def test_service_health_not_found(self, client: AsyncClient):
        resp = await client.get("/api/services/nonexistent-id/health")
        assert resp.status_code == 404

    @pytest.mark.asyncio
    async def test_service_health_no_deployments(self, client: AsyncClient):
        create_resp = await client.post("/api/services", json={"name": "healthy-service"})
        service_id = create_resp.json()["id"]
        resp = await client.get(f"/api/services/{service_id}/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["service_id"] == service_id
        assert body["latest_deployment_id"] is None


class TestAlertsEndpoint:
    @pytest.mark.asyncio
    async def test_list_alerts_empty(self, client: AsyncClient):
        resp = await client.get("/api/alerts")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    @pytest.mark.asyncio
    async def test_list_alerts_filter_by_severity(self, client: AsyncClient):
        resp = await client.get("/api/alerts?severity=critical")
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_list_alerts_filter_by_type(self, client: AsyncClient):
        resp = await client.get("/api/alerts?alert_type=anomaly")
        assert resp.status_code == 200


class TestMetricsSummaryEndpoint:
    @pytest.mark.asyncio
    async def test_metrics_summary_returns_correct_schema(self, client: AsyncClient):
        resp = await client.get("/api/metrics/summary")
        assert resp.status_code == 200
        body = resp.json()
        assert "total_today" in body
        assert "in_progress" in body
        assert "failures_24h" in body
        assert "avg_duration_7d" in body
        assert "global_stats" in body

    @pytest.mark.asyncio
    async def test_metrics_summary_numeric_values(self, client: AsyncClient):
        resp = await client.get("/api/metrics/summary")
        body = resp.json()
        assert isinstance(body["total_today"], int)
        assert isinstance(body["in_progress"], int)
        assert isinstance(body["failures_24h"], int)
        assert isinstance(body["avg_duration_7d"], (int, float))
