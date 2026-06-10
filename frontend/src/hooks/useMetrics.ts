import { useState, useEffect } from "react";
import { getMetricsSummary } from "../lib/api";
import type { MetricsSummary } from "../types";

export function useMetrics(intervalMs = 5000) {
  const [metrics, setMetrics] = useState<MetricsSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetch = () => {
      getMetricsSummary()
        .then((data) => {
          setMetrics(data);
          setError(null);
        })
        .catch((e) => setError(e.message));
    };

    fetch();
    const interval = setInterval(fetch, intervalMs);
    return () => clearInterval(interval);
  }, [intervalMs]);

  return { metrics, error };
}
