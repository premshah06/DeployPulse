import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { pageVariants, listItemVariants, listContainerVariants } from "../lib/animations";
import { getAlerts } from "../lib/api";
import type { Alert } from "../types";

const SEVERITY_COLOR: Record<string, string> = {
  critical: "border-l-[#f74f4f] bg-[#f74f4f08]",
  high: "border-l-[#f74f4f] bg-[#f74f4f05]",
  medium: "border-l-[#f79c4f] bg-[#f79c4f05]",
  low: "border-l-[#4f8ef7] bg-[#4f8ef705]",
};

const SEVERITY_DOT: Record<string, string> = {
  critical: "bg-[#f74f4f]",
  high: "bg-[#f74f4f]",
  medium: "bg-[#f79c4f]",
  low: "bg-[#4f8ef7]",
};

export function Anomalies() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetch = () => {
      getAlerts({ alert_type: "anomaly", limit: 50 })
        .then(setAlerts)
        .catch(console.error)
        .finally(() => setLoading(false));
    };
    fetch();
    const interval = setInterval(fetch, 15000);
    return () => clearInterval(interval);
  }, []);

  const criticalCount = alerts.filter((a) => a.severity === "critical").length;
  const highCount = alerts.filter((a) => a.severity === "high").length;

  return (
    <motion.div
      variants={pageVariants}
      initial="initial"
      animate="animate"
      exit="exit"
      className="space-y-5"
    >
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-xl font-bold text-[#e8eaf0]">Anomaly Detection</h1>
          <p className="text-xs text-[#8892a4] mt-1">
            IsolationForest scores on deployment duration, hour of day, and day of week
          </p>
        </div>
        {(criticalCount > 0 || highCount > 0) && (
          <div className="flex gap-2">
            {criticalCount > 0 && (
              <span className="text-xs px-2 py-1 rounded bg-[#f74f4f18] text-[#f74f4f] border border-[#f74f4f]/30">
                {criticalCount} critical
              </span>
            )}
            {highCount > 0 && (
              <span className="text-xs px-2 py-1 rounded bg-[#f79c4f18] text-[#f79c4f] border border-[#f79c4f]/30">
                {highCount} high
              </span>
            )}
          </div>
        )}
      </div>

      {loading ? (
        <div className="text-sm text-[#5a6377] text-center py-8">Loading...</div>
      ) : alerts.length === 0 ? (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="bg-[#1a1d27] rounded-xl border border-[#2a2f45] p-8 text-center"
        >
          <div className="text-[#34c77b] text-2xl mb-2">✓</div>
          <p className="text-[#8892a4] text-sm">No anomalies detected</p>
          <p className="text-[#5a6377] text-xs mt-1">
            The anomaly detector will flag deployments with unusual duration patterns
          </p>
        </motion.div>
      ) : (
        <motion.div
          variants={listContainerVariants}
          initial="initial"
          animate="animate"
          className="space-y-3"
        >
          <AnimatePresence>
            {alerts.map((alert) => (
              <motion.div
                key={alert.id}
                variants={listItemVariants}
                exit="exit"
                layout
                className={`rounded-xl border border-[#2a2f45] border-l-4 p-4 ${SEVERITY_COLOR[alert.severity] || SEVERITY_COLOR.low}`}
              >
                <div className="flex items-start gap-3">
                  <div
                    className={`w-2 h-2 rounded-full mt-1.5 flex-shrink-0 ${SEVERITY_DOT[alert.severity] || "bg-[#4f8ef7]"}`}
                  />
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-xs font-semibold text-[#e8eaf0] uppercase">
                        {alert.severity}
                      </span>
                      <span className="text-xs text-[#5a6377]">·</span>
                      <span className="text-xs text-[#8892a4]">{alert.alert_type}</span>
                    </div>
                    <p className="text-sm text-[#e8eaf0]">{alert.message}</p>
                    <div className="flex items-center gap-3 mt-2">
                      <span className="font-mono text-xs text-[#5a6377]">
                        deployment: {alert.deployment_id.slice(0, 8)}
                      </span>
                      <span className="text-xs text-[#5a6377]">
                        {new Date(alert.created_at).toLocaleString()}
                      </span>
                    </div>
                  </div>
                </div>
              </motion.div>
            ))}
          </AnimatePresence>
        </motion.div>
      )}
    </motion.div>
  );
}
