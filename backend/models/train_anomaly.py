"""
Train IsolationForest on synthetic deployment duration data and export to ONNX.

Run once before starting the stack:
    python backend/models/train_anomaly.py

Output: backend/models/anomaly_model.onnx
"""

import logging
import os
import numpy as np
from pathlib import Path

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

OUTPUT_PATH = Path(__file__).parent / "anomaly_model.onnx"

# Service profiles: (mean_duration, std_deviation) in seconds
SERVICE_PROFILES = [
    ("api-gateway", 120, 20),
    ("auth-service", 90, 15),
    ("payment-service", 180, 30),
    ("notification-service", 60, 10),
    ("data-pipeline", 300, 60),
]

RECORDS_PER_SERVICE = 500
ANOMALY_COUNT = 50
RANDOM_SEED = 42


def generate_training_data() -> np.ndarray:
    rng = np.random.default_rng(RANDOM_SEED)
    samples = []

    for _, mean_dur, std_dur in SERVICE_PROFILES:
        # Normal deployments: Gaussian distribution around service mean
        durations = rng.normal(mean_dur, std_dur, RECORDS_PER_SERVICE)
        durations = np.clip(durations, 10, None)  # minimum 10s

        # Realistic time distribution: mostly business hours
        hours = rng.choice(range(24), RECORDS_PER_SERVICE, p=_business_hour_weights())
        days = rng.integers(0, 7, RECORDS_PER_SERVICE)

        for d, h, day in zip(durations, hours, days):
            samples.append([d, h, day])

    # Inject anomalies: 3x+ normal duration, often at odd hours
    for _, mean_dur, std_dur in SERVICE_PROFILES[:2]:
        anomalous_durations = rng.normal(mean_dur * 4, std_dur, ANOMALY_COUNT // 2)
        anomalous_durations = np.clip(anomalous_durations, mean_dur * 3, None)
        hours = rng.integers(0, 6, ANOMALY_COUNT // 2)  # 3am deployments
        days = rng.integers(0, 7, ANOMALY_COUNT // 2)
        for d, h, day in zip(anomalous_durations, hours, days):
            samples.append([d, h, day])

    return np.array(samples, dtype=np.float32)


def _business_hour_weights() -> list[float]:
    """Probability distribution over 24 hours — peaks at 9am-5pm."""
    weights = [0.01] * 24
    for h in range(9, 18):
        weights[h] = 0.08
    for h in range(6, 9):
        weights[h] = 0.02
    for h in range(18, 22):
        weights[h] = 0.03
    total = sum(weights)
    return [w / total for w in weights]


def train_and_export():
    from sklearn.ensemble import IsolationForest
    from skl2onnx import convert_sklearn
    from skl2onnx.common.data_types import FloatTensorType

    logger.info("Generating training data...")
    X = generate_training_data()
    logger.info("Training on %d samples (%d features each)", len(X), X.shape[1])

    model = IsolationForest(
        n_estimators=100,
        contamination=0.1,
        random_state=RANDOM_SEED,
        max_samples="auto",
    )
    model.fit(X)

    # Verify anomaly detection works on our injected anomalies
    normal_sample = np.array([[120.0, 14.0, 2.0]], dtype=np.float32)  # 2min at 2pm Tuesday
    anomaly_sample = np.array([[600.0, 3.0, 6.0]], dtype=np.float32)  # 10min at 3am Sunday

    normal_pred = model.predict(normal_sample)[0]
    anomaly_pred = model.predict(anomaly_sample)[0]

    logger.info("Validation — normal sample prediction: %d (expected 1)", normal_pred)
    logger.info("Validation — anomaly sample prediction: %d (expected -1)", anomaly_pred)

    if anomaly_pred != -1:
        logger.warning("Model did not flag obvious anomaly — check training data")

    # Export to ONNX — no sklearn at inference time
    initial_types = [("float_input", FloatTensorType([None, 3]))]
    onnx_model = convert_sklearn(model, initial_types=initial_types, target_opset=17)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "wb") as f:
        f.write(onnx_model.SerializeToString())

    logger.info("Model exported to %s (%d bytes)", OUTPUT_PATH, OUTPUT_PATH.stat().st_size)
    return str(OUTPUT_PATH)


if __name__ == "__main__":
    train_and_export()
