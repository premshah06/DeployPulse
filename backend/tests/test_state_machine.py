import pytest
from backend.api.models.deployment import DeploymentStatus
from backend.processor.state_machine import DeploymentStateMachine


class TestValidTransitions:
    def test_pending_to_running(self):
        sm = DeploymentStateMachine(DeploymentStatus.PENDING)
        result = sm.transition(DeploymentStatus.RUNNING)
        assert result == DeploymentStatus.RUNNING
        assert sm.status == DeploymentStatus.RUNNING

    def test_pending_to_cancelled(self):
        sm = DeploymentStateMachine(DeploymentStatus.PENDING)
        sm.transition(DeploymentStatus.CANCELLED)
        assert sm.status == DeploymentStatus.CANCELLED

    def test_running_to_success(self):
        sm = DeploymentStateMachine(DeploymentStatus.RUNNING)
        sm.transition(DeploymentStatus.SUCCESS)
        assert sm.status == DeploymentStatus.SUCCESS

    def test_running_to_failed(self):
        sm = DeploymentStateMachine(DeploymentStatus.RUNNING)
        sm.transition(DeploymentStatus.FAILED)
        assert sm.status == DeploymentStatus.FAILED

    def test_running_to_rolled_back(self):
        sm = DeploymentStateMachine(DeploymentStatus.RUNNING)
        sm.transition(DeploymentStatus.ROLLED_BACK)
        assert sm.status == DeploymentStatus.ROLLED_BACK

    def test_full_lifecycle_success(self):
        sm = DeploymentStateMachine(DeploymentStatus.PENDING)
        sm.transition(DeploymentStatus.RUNNING)
        sm.transition(DeploymentStatus.SUCCESS)
        assert sm.status == DeploymentStatus.SUCCESS

    def test_full_lifecycle_failed(self):
        sm = DeploymentStateMachine(DeploymentStatus.PENDING)
        sm.transition(DeploymentStatus.RUNNING)
        sm.transition(DeploymentStatus.FAILED)
        assert sm.status == DeploymentStatus.FAILED


class TestInvalidTransitions:
    def test_success_cannot_go_to_running(self):
        sm = DeploymentStateMachine(DeploymentStatus.SUCCESS)
        with pytest.raises(ValueError, match="Invalid transition"):
            sm.transition(DeploymentStatus.RUNNING)

    def test_success_cannot_go_to_failed(self):
        sm = DeploymentStateMachine(DeploymentStatus.SUCCESS)
        with pytest.raises(ValueError, match="Invalid transition"):
            sm.transition(DeploymentStatus.FAILED)

    def test_failed_cannot_go_to_running(self):
        sm = DeploymentStateMachine(DeploymentStatus.FAILED)
        with pytest.raises(ValueError, match="Invalid transition"):
            sm.transition(DeploymentStatus.RUNNING)

    def test_failed_cannot_go_to_success(self):
        sm = DeploymentStateMachine(DeploymentStatus.FAILED)
        with pytest.raises(ValueError, match="Invalid transition"):
            sm.transition(DeploymentStatus.SUCCESS)

    def test_cancelled_is_terminal(self):
        sm = DeploymentStateMachine(DeploymentStatus.CANCELLED)
        with pytest.raises(ValueError, match="Invalid transition"):
            sm.transition(DeploymentStatus.RUNNING)

    def test_rolled_back_cannot_go_to_success(self):
        sm = DeploymentStateMachine(DeploymentStatus.ROLLED_BACK)
        with pytest.raises(ValueError, match="Invalid transition"):
            sm.transition(DeploymentStatus.SUCCESS)

    def test_pending_cannot_skip_to_success(self):
        sm = DeploymentStateMachine(DeploymentStatus.PENDING)
        with pytest.raises(ValueError, match="Invalid transition"):
            sm.transition(DeploymentStatus.SUCCESS)

    def test_pending_cannot_skip_to_failed(self):
        sm = DeploymentStateMachine(DeploymentStatus.PENDING)
        with pytest.raises(ValueError, match="Invalid transition"):
            sm.transition(DeploymentStatus.FAILED)


class TestStateMachineHelpers:
    def test_can_transition_returns_true_for_valid(self):
        sm = DeploymentStateMachine(DeploymentStatus.RUNNING)
        assert sm.can_transition(DeploymentStatus.SUCCESS) is True

    def test_can_transition_returns_false_for_invalid(self):
        sm = DeploymentStateMachine(DeploymentStatus.SUCCESS)
        assert sm.can_transition(DeploymentStatus.RUNNING) is False

    def test_is_terminal_for_success(self):
        sm = DeploymentStateMachine(DeploymentStatus.SUCCESS)
        assert sm.is_terminal is True

    def test_is_terminal_for_failed(self):
        sm = DeploymentStateMachine(DeploymentStatus.FAILED)
        assert sm.is_terminal is True

    def test_is_terminal_for_cancelled(self):
        sm = DeploymentStateMachine(DeploymentStatus.CANCELLED)
        assert sm.is_terminal is True

    def test_not_terminal_for_pending(self):
        sm = DeploymentStateMachine(DeploymentStatus.PENDING)
        assert sm.is_terminal is False

    def test_not_terminal_for_running(self):
        sm = DeploymentStateMachine(DeploymentStatus.RUNNING)
        assert sm.is_terminal is False

    def test_status_unchanged_after_invalid_transition(self):
        sm = DeploymentStateMachine(DeploymentStatus.SUCCESS)
        try:
            sm.transition(DeploymentStatus.RUNNING)
        except ValueError:
            pass
        assert sm.status == DeploymentStatus.SUCCESS
