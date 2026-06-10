import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

import numpy as np

logger = logging.getLogger(__name__)

# Loaded once at startup; None means model file is missing (graceful degradation)
_onnx_session = None


def load_model(model_path: Optional[str] = None) -> bool:
    """Load ONNX model. Returns True if successful."""
    global _onnx_session
    try:
        import onnxruntime as ort

        path = model_path or "/app/models/anomaly_model.onnx"
        if not Path(path).exists():
            logger.warning("Anomaly model not found at %s — detection disabled", path)
            return False

        _onnx_session = ort.InferenceSession(path, providers=["CPUExecutionProvider"])
        logger.info("Anomaly model loaded from %s", path)
        return True
    except Exception as e:
        logger.error("Failed to load anomaly model: %s", e)
        return False


def score_deployment(
    duration_seconds: float,
    started_at: datetime,
) -> tuple[float, bool]:
    """
    Score a deployment for anomaly.

    Features: [duration_seconds, hour_of_day, day_of_week]
    Returns (score, is_anomaly). Lower score = more anomalous.
    IsolationForest convention: negative score means anomaly.
    """
    if _onnx_session is None:
        return 0.0, False

    hour = started_at.hour
    day = started_at.weekday()

    features = np.array([[duration_seconds, hour, day]], dtype=np.float32)

    try:
        input_name = _onnx_session.get_inputs()[0].name
        # IsolationForest ONNX output: [label, scores]
        # label: 1 = normal, -1 = anomaly
        outputs = _onnx_session.run(None, {input_name: features})

        # skl2onnx wraps IsolationForest decision_function scores in a dict output
        # output[0] = predicted labels, output[1] = {"scores": array}
        label = int(outputs[0][0])
        score_dict = outputs[1]
        score = float(score_dict["scores"][0]) if isinstance(score_dict, dict) else float(outputs[1][0])

        is_anomaly = label == -1
        return score, is_anomaly
    except Exception as e:
        logger.error("Anomaly scoring failed: %s", e)
        return 0.0, False


def severity_from_score(score: float) -> str:
    """Map anomaly score to alert severity."""
    if score < -0.2:
        return "critical"
    elif score < -0.1:
        return "high"
    elif score < 0.0:
        return "medium"
    return "low"
