---
name: project-deploypulse
description: DeployPulse — self-hosted deployment tracking platform, full build context
metadata:
  type: project
---

Full project built from scratch per master build prompt. 88 files, 7 Docker services.

**Why:** Portfolio project demonstrating real-time systems design — Kafka stream processing, ONNX ML inference, Socket.io live dashboard, Terraform AWS+GCP IaC.

**Key architecture decisions:**
- Kafka (not Redis pub/sub) for deployment events because ordering guarantees matter for the state machine
- ONNX at inference time (not sklearn) — no ML framework overhead in the processor
- Socket.io push (not polling) for live deployments on the frontend
- Separate processor process so API latency is independent of event processing lag

**State machine transitions (enforced, tested):**
PENDING → RUNNING → SUCCESS | FAILED | ROLLED_BACK
PENDING → CANCELLED
All terminal states reject further transitions (ValueError).

**Anomaly detection features:** [duration_seconds, hour_of_day, day_of_week]
Model: IsolationForest → ONNX, trained by `python backend/models/train_anomaly.py`

**Framer Motion UI spec implemented (2026-06-10):** Full animation variant set in
`frontend/src/lib/animations.ts` (pageVariants, cardVariants, listContainer/listItem,
statCard, statusChanged, failedShake, successFlash, toast, accordion, pulse). App
converted from state-based pages to react-router (BrowserRouter in main.tsx,
AnimatePresence mode="wait" keyed on pathname). DeploymentCard detects status changes
via prevStatus ref + useAnimationControls — shake on failed, green boxShadow flash on
success (boxShadow doubles as card border, so no CSS border on that element). Backend
`broadcast_live_deployments` keeps terminal deployments in the live feed for 10s after
completed_at (`_is_live` in api/main.py) so the dashboard can animate final status
before AnimatePresence exit.

**Local dev env:** `.venv` at repo root (Python 3.13 from /opt/anaconda3) with backend
requirements. 2 metrics-summary tests fail outside Docker (need Redis at `redis:6379`);
the other 50 pass. Frontend builds with `npm run build`.

**How to apply:** Next conversation should run `docker compose up --build` and verify simulator data flows to dashboard within 30s.
