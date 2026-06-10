export type DeploymentStatus =
  | "pending"
  | "running"
  | "success"
  | "failed"
  | "rolled_back"
  | "cancelled";

export type Environment = "production" | "staging" | "development";

export type AlertSeverity = "low" | "medium" | "high" | "critical";

export interface Deployment {
  id: string;
  service_id: string;
  service_name: string | null;
  version: string;
  environment: Environment;
  status: DeploymentStatus;
  started_at: string;
  completed_at: string | null;
  triggered_by: string | null;
  duration_seconds: number | null;
  instance_count: number;
  instances_updated: number;
}

export interface DeploymentEvent {
  id: string;
  deployment_id: string;
  event_type: string;
  payload: string | null;
  timestamp: string;
}

export interface DeploymentDetail extends Deployment {
  events: DeploymentEvent[];
}

export interface Service {
  id: string;
  name: string;
  repo_url: string | null;
  created_at: string;
}

export interface ServiceHealth {
  service_id: string;
  service_name: string;
  latest_deployment_id: string | null;
  latest_status: DeploymentStatus | null;
  latest_version: string | null;
  latest_environment: Environment | null;
  last_deployed_at: string | null;
}

export interface Alert {
  id: string;
  deployment_id: string;
  alert_type: string;
  message: string;
  severity: AlertSeverity;
  created_at: string;
}

export interface MetricsSummary {
  total_today: number;
  in_progress: number;
  failures_24h: number;
  avg_duration_7d: number;
  global_stats: Record<string, number>;
}
