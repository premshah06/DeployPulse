from backend.api.models.deployment import DeploymentStatus

# Valid state transitions — enforced strictly; any other transition raises ValueError
VALID_TRANSITIONS: dict[DeploymentStatus, set[DeploymentStatus]] = {
    DeploymentStatus.PENDING: {DeploymentStatus.RUNNING, DeploymentStatus.CANCELLED},
    DeploymentStatus.RUNNING: {
        DeploymentStatus.SUCCESS,
        DeploymentStatus.FAILED,
        DeploymentStatus.ROLLED_BACK,
    },
    DeploymentStatus.SUCCESS: set(),
    DeploymentStatus.FAILED: set(),
    DeploymentStatus.ROLLED_BACK: set(),
    DeploymentStatus.CANCELLED: set(),
}


class DeploymentStateMachine:
    def __init__(self, current_status: DeploymentStatus):
        self.status = current_status

    def transition(self, new_status: DeploymentStatus) -> DeploymentStatus:
        allowed = VALID_TRANSITIONS.get(self.status, set())
        if new_status not in allowed:
            raise ValueError(
                f"Invalid transition: {self.status} → {new_status}. "
                f"Allowed from {self.status}: {allowed or 'none (terminal state)'}"
            )
        self.status = new_status
        return self.status

    def can_transition(self, new_status: DeploymentStatus) -> bool:
        return new_status in VALID_TRANSITIONS.get(self.status, set())

    @property
    def is_terminal(self) -> bool:
        return not VALID_TRANSITIONS.get(self.status, set())
