"""
Tests for anomaly detection. The ONNX model must be pre-trained before running.
If model file is absent, anomaly tests are skipped gracefully.
"""

import os
import pytest
import numpy as np
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

from backend.processor.anomaly import (
    load_model,
    score_deployment,
    severity_from_score,
)

MODEL_PATH = Path(__file__).parent.parent / "models" / "anomaly_model.onnx"
MODEL_AVAILABLE = MODEL_PATH.exists()

skip_no_model = pytest.mark.skipif(
    not MODEL_AVAILABLE,
    reason="anomaly_model.onnx not found — run python backend/models/train_anomaly.py first",
)


class TestSeverityMapping:
    def test_critical_severity(self):
        assert severity_from_score(-0.25) == "critical"

    def test_high_severity(self):
        assert severity_from_score(-0.15) == "high"

    def test_medium_severity(self):
        assert severity_from_score(-0.05) == "medium"

    def test_low_severity_at_boundary(self):
        assert severity_from_score(0.0) == "low"

    def test_low_severity_positive(self):
        assert severity_from_score(0.1) == "low"


class TestScoreWithoutModel:
    def test_returns_zero_score_when_no_model(self):
        with patch("backend.processor.anomaly._onnx_session", None):
            score, is_anomaly = score_deployment(120.0, datetime(2024, 1, 15, 14, 0))
            assert score == 0.0
            assert is_anomaly is False


@skip_no_model
class TestScoreWithModel:
    @pytest.fixture(autouse=True)
    def load_onnx(self):
        success = load_model(str(MODEL_PATH))
        assert success, "Model should load from test path"

    def test_normal_deployment_not_flagged(self):
        """2-minute deployment at 2pm Tuesday — normal for api-gateway."""
        started_at = datetime(2024, 1, 16, 14, 0)  # 2pm Tuesday
        score, is_anomaly = score_deployment(120.0, started_at)
        assert is_anomaly is False, f"Normal deployment should not be flagged (score={score})"

    def test_extremely_long_deployment_flagged(self):
        """10-minute deployment at 3am Sunday — should be anomalous."""
        started_at = datetime(2024, 1, 21, 3, 0)  # 3am Sunday
        score, is_anomaly = score_deployment(600.0, started_at)
        assert is_anomaly is True, f"Anomalous deployment should be flagged (score={score})"

    def test_score_lower_for_anomaly(self):
        """Anomalous deployments should have lower (more negative) scores."""
        normal_started = datetime(2024, 1, 16, 14, 0)
        anomaly_started = datetime(2024, 1, 21, 3, 0)

        normal_score, _ = score_deployment(120.0, normal_started)
        anomaly_score, _ = score_deployment(600.0, anomaly_started)

        assert anomaly_score < normal_score, (
            f"Anomaly score ({anomaly_score}) should be lower than normal ({normal_score})"
        )


class TestLoadModel:
    def test_load_model_missing_file(self):
        result = load_model("/nonexistent/path/model.onnx")
        assert result is False

    @skip_no_model
    def test_load_model_valid_file(self):
        result = load_model(str(MODEL_PATH))
        assert result is True
