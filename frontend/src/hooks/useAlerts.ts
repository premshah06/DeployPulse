import { useEffect } from "react";
import { getAlerts } from "../lib/api";
import { useDeploymentStore } from "../store/deploymentStore";

export function useAlerts() {
  const { alerts, addAlert, dismissAlert } = useDeploymentStore();

  useEffect(() => {
    // Poll for new alerts every 15s — alerts are low-frequency, REST is fine here
    const fetchAlerts = () => {
      getAlerts({ limit: 5 })
        .then((newAlerts) => {
          newAlerts.forEach((a) => {
            const exists = alerts.find((existing) => existing.id === a.id);
            if (!exists) addAlert(a);
          });
        })
        .catch(console.error);
    };

    fetchAlerts();
    const interval = setInterval(fetchAlerts, 15000);
    return () => clearInterval(interval);
  }, [alerts, addAlert]);

  return { alerts, dismissAlert };
}
