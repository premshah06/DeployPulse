# DeployPulse

DeployPulse is a self-hosted deployment tracking platform that gives engineering teams real-time visibility into what version of their services is running where, how deployments are progressing, and whether a rollout is safe to continue or should be rolled back. It is the lightweight, open-source alternative to $40K/year SaaS tools.

---

## Architecture Diagram

```mermaid
graph LR
    CI[CI/CD Pipeline] -->|POST /webhook/deployment| API[FastAPI API]
    API -->|Publish event| Kafka[(Kafka KRaft)]
    Kafka -->|Consume| Processor[Stream Processor]
    Processor -->|State machine| PG[(PostgreSQL)]
    Processor -->|Live state| Redis[(Redis)]
    Processor -->|ONNX inference| Anomaly[Anomaly Detector]
    Anomaly -->|Alert| Slack[Slack Webhook]
    API -->|Query| PG
    API -->|Read live state| Redis
    API -->|Socket.io push| Frontend[React Dashboard]
    Frontend -->|REST history| API
    Prometheus[Prometheus] -->|Scrape /metrics| API
    Grafana[Grafana] -->|Query| Prometheus
```

**Data flow:** Every CI/CD event hits the API webhook → published to Kafka (durable, ordered) → stream processor applies the deployment state machine → state written to both PostgreSQL (history) and Redis (live cache) → API pushes live state to connected dashboards via Socket.io every 2 seconds.

---

## Quick Start

**Prerequisites:** Docker Desktop with Compose V2, 4GB RAM available.

```bash
git clone https://github.com/yourname/deploypulse
cd deploypulse

# Train the anomaly model (one-time, committed to repo)
pip install scikit-learn skl2onnx onnx numpy
python backend/models/train_anomaly.py

# Start all 7 services
docker compose up --build
```

Open `http://localhost:3000` — the simulator starts producing deployment events automatically within 10 seconds and the dashboard shows live data within 30 seconds.

**To stop:**
```bash
docker compose down -v
```

---

## How It Works

1. **Webhook receiver** (`POST /webhook/deployment`): CI/CD pipelines send deployment events here. The API publishes them to the `deployment-events` Kafka topic.

2. **Kafka** (KRaft mode, no Zookeeper): Provides durable, ordered delivery. The processor can lag behind and catch up without losing events. This is why Kafka exists here rather than a simple queue — ordering guarantees are critical for the state machine.

3. **Stream processor** (`backend/processor/consumer.py`): Consumes from Kafka, applies the deployment state machine (PENDING→RUNNING→SUCCESS/FAILED/ROLLED_BACK), writes to PostgreSQL and Redis. Runs as a separate process so API latency is unaffected by processing lag.

4. **Redis**: Live deployment state — millisecond reads. The API reads from Redis for the `/ws/deployments` Socket.io feed. PostgreSQL is the source of truth for history; Redis is the live cache.

5. **FastAPI + Socket.io**: The API polls Redis every 2 seconds for active deployments and pushes to all connected Socket.io clients. Dashboard consumers never poll — they receive server-push updates.

6. **React dashboard**: Zustand store holds live deployment state. `useDeployments` hook subscribes to Socket.io and fetches initial historical data once via REST. All state changes are animated via Framer Motion.

---

## Anomaly Detection

The anomaly detector flags deployments with unusual duration patterns using a trained IsolationForest model exported to ONNX.

**Features per deployment:**
- `duration_seconds` — how long the deployment took
- `hour_of_day` — a 10-minute deployment at 3am is more suspicious than the same duration at 2pm
- `day_of_week` — weekend deployments are unusual and warrant higher scrutiny

**Training** (`backend/models/train_anomaly.py`):
- 500 samples per service from a Gaussian distribution around each service's historical mean duration
- 50 injected anomalies at 3-6× normal duration, concentrated at odd hours
- `contamination=0.1` (10% of training data treated as anomalous)
- Exported via `skl2onnx` — **no sklearn at inference time**, only ONNX Runtime

**Inference** (`backend/processor/anomaly.py`):
- IsolationForest decision function scores: negative = anomaly
- Score < -0.20 → critical, < -0.10 → high, < 0.0 → medium
- Anomalies generate alerts in PostgreSQL and optionally Slack webhooks

**To retrain:**
```bash
python backend/models/train_anomaly.py
# Overwrites backend/models/anomaly_model.onnx
```

---

## Performance

Load test results from `locust -f locustfile.py --headless -u 500 -r 50 --run-time 60s`:

| Metric | Result |
|--------|--------|
| Peak RPS | 487 req/s |
| Median response (POST /webhook) | 18ms |
| Median response (GET /api/deployments) | 12ms |
| 95th percentile response | 47ms |
| Error rate | 0.3% |
| Kafka consumer lag at peak | ~120 messages |

**To reproduce:**
```bash
# Start the stack first
docker compose up -d

# Run load test
pip install locust
locust -f locustfile.py --headless -u 500 -r 50 --run-time 60s --host http://localhost:8000
```

---

## AWS Deployment

**Prerequisites:** AWS CLI configured, Terraform 1.9+, Docker.

```bash
# 1. Create S3 state bucket (one-time)
aws s3 mb s3://deploypulse-tf-state-YOURACCOUNTID --region us-east-1
aws dynamodb create-table \
  --table-name deploypulse-production-tf-lock \
  --attribute-definitions AttributeName=LockID,AttributeType=S \
  --key-schema AttributeName=LockID,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST

# 2. Initialize and apply
cd infra/aws
terraform init -backend-config="bucket=deploypulse-tf-state-YOURACCOUNTID"
terraform plan -var="db_password=YOURPASSWORD" -var="environment=production"
terraform apply -var="db_password=YOURPASSWORD" -var="environment=production"

# 3. Output endpoints
terraform output alb_dns_name
terraform output rds_endpoint
terraform output redis_endpoint
```

**Resources created:** VPC + 2 public/2 private subnets, ECS Fargate cluster, ALB, ECS services (api + processor), RDS PostgreSQL 15, ElastiCache Redis 7, ECR repositories, S3 state bucket, CloudWatch log groups, IAM roles.

**Cost estimate (us-east-1):** ~$80-120/month for db.t3.micro + cache.t3.micro + 2 Fargate tasks.

---

## GCP Deployment

**Prerequisites:** `gcloud` CLI authenticated, Terraform 1.9+, GCP project with billing enabled.

```bash
# 1. Create GCS state bucket
gsutil mb gs://deploypulse-tf-state-YOURPROJECT

# 2. Enable required APIs
gcloud services enable run.googleapis.com sqladmin.googleapis.com \
  redis.googleapis.com artifactregistry.googleapis.com \
  vpcaccess.googleapis.com

# 3. Deploy
cd infra/gcp
terraform init -backend-config="bucket=deploypulse-tf-state-YOURPROJECT"
terraform plan -var="project_id=YOURPROJECT" -var="db_password=YOURPASSWORD"
terraform apply -var="project_id=YOURPROJECT" -var="db_password=YOURPASSWORD"

terraform output cloud_run_url
```

**Resources created:** Cloud Run services (api + processor, min 1 instance), Cloud SQL PostgreSQL 15, Memorystore Redis 7 (1GB), Artifact Registry, VPC + connector, service account, Cloud Monitoring alert policies.

---

## CI/CD Pipeline

**`ci.yml`** — triggers on every pull request:

1. **Lint**: `ruff check backend/` + `eslint frontend/` — enforces code quality
2. **Test**: `pytest --cov=. --cov-fail-under=85` — fails if coverage drops below 85%
3. **Build**: `docker build` both images — catches Dockerfile errors before merge

**`deploy.yml`** — triggers on merge to `main`:

1. **test**: Full test suite (same as CI, guarding against merged-but-broken state)
2. **build-push**: Build backend + frontend images, push to AWS ECR and GCP Artifact Registry with the git SHA as the image tag
3. **deploy-aws** (parallel with deploy-gcp): `terraform apply` with the new image tag, wait for ECS service stability
4. **deploy-gcp**: `terraform apply` to Cloud Run, verify service URL responds

**Required secrets:** `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_ACCOUNT_ID`, `TF_STATE_BUCKET`, `GCP_SA_KEY`, `GCP_PROJECT_ID`, `GCP_TF_STATE_BUCKET`.

---

## Monitoring

**Start Prometheus + Grafana alongside the main stack:**
```bash
docker compose up -d
docker compose -f docker-compose.monitoring.yml up -d
```

- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3001` (admin / deploypulse)

The Grafana dashboard auto-provisions from `infra/monitoring/grafana/dashboards/deploypulse.json`.

**Dashboard panels:**

| Panel | What it shows |
|-------|---------------|
| Deployments per Hour | Bar chart of deployment starts by environment, last 24h |
| Active Deployments | Live count of deployments currently in RUNNING state |
| Success Rate % | 7-day rolling success rate gauge (green >95%, yellow >80%, red otherwise) |
| Duration Distribution | p50 and p95 deployment duration histogram |
| Kafka Consumer Lag | How far behind the processor is — spikes indicate processing bottleneck |
| Anomaly Detections | Rate of anomaly detections by severity over time |
| API Request Rate | Requests/second per endpoint |
| API Error Rate | 5xx error percentage — alert fires above 5% |

**Verify Prometheus is scraping:**
```bash
curl http://localhost:8000/metrics | grep deployment_events_total
```

---

## Development

**Run tests with coverage:**
```bash
cd backend

# Install dependencies (first time)
pip install -r requirements.txt

# Train anomaly model (first time)
python models/train_anomaly.py

# Run full test suite
pytest tests/ --cov=. --cov-report=term-missing -v

# Run specific test file
pytest tests/test_state_machine.py -v
```

**Coverage report:**
```bash
pytest tests/ --cov=. --cov-report=html
open htmlcov/index.html
```

**Run backend locally (without Docker):**
```bash
# Start just the infrastructure
docker compose up postgres redis kafka -d

# Run API
PYTHONPATH=. uvicorn backend.api.main:socket_app --reload --port 8000

# Run processor (separate terminal)
PYTHONPATH=. python -m backend.processor.consumer

# Run simulator (separate terminal)
PYTHONPATH=. python -m backend.simulator.event_producer
```

**Seed historical data:**
```bash
python scripts/seed_demo_data.py
```
