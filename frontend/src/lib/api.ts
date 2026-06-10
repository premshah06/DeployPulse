import axios from "axios";
import type {
  Deployment,
  DeploymentDetail,
  Service,
  ServiceHealth,
  Alert,
  MetricsSummary,
} from "../types";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "",
  timeout: 10000,
});

export const getDeployments = (params?: {
  service_id?: string;
  environment?: string;
  status?: string;
  limit?: number;
  offset?: number;
}): Promise<Deployment[]> =>
  api.get("/api/deployments", { params }).then((r) => r.data);

export const getDeployment = (id: string): Promise<DeploymentDetail> =>
  api.get(`/api/deployments/${id}`).then((r) => r.data);

export const getServices = (): Promise<Service[]> =>
  api.get("/api/services").then((r) => r.data);

export const getServiceHealth = (serviceId: string): Promise<ServiceHealth> =>
  api.get(`/api/services/${serviceId}/health`).then((r) => r.data);

export const getAlerts = (params?: {
  deployment_id?: string;
  severity?: string;
  alert_type?: string;
  limit?: number;
}): Promise<Alert[]> => api.get("/api/alerts", { params }).then((r) => r.data);

export const getMetricsSummary = (): Promise<MetricsSummary> =>
  api.get("/api/metrics/summary").then((r) => r.data);

export default api;
