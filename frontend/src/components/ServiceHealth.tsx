import { motion } from "framer-motion";
import { statCardVariants, pulseVariants } from "../lib/animations";
import type { ServiceHealth } from "../types";
import { StatusBadge } from "./StatusBadge";

interface Props {
  health: ServiceHealth;
}

export function ServiceHealthCard({ health }: Props) {
  const isHealthy = health.latest_status === "success";
  const isRunning = health.latest_status === "running";
  const isFailed = health.latest_status === "failed";

  return (
    <motion.div
      variants={statCardVariants}
      className="bg-[#1a1d27] rounded-xl border border-[#2a2f45] p-4 hover:border-[#4f8ef7]/40 transition-colors"
    >
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-2">
          {/* Health indicator dot with pulse for running */}
          <motion.div
            className={`w-2.5 h-2.5 rounded-full ${
              isHealthy
                ? "bg-[#34c77b]"
                : isRunning
                ? "bg-[#4f8ef7]"
                : isFailed
                ? "bg-[#f74f4f]"
                : "bg-[#5a6377]"
            }`}
            variants={pulseVariants}
            animate={isRunning ? "pulse" : undefined}
          />
          <h3 className="text-sm font-semibold text-[#e8eaf0]">
            {health.service_name}
          </h3>
        </div>
        {health.latest_status && (
          <StatusBadge status={health.latest_status} />
        )}
      </div>

      <div className="space-y-1">
        {health.latest_version && (
          <p className="text-xs text-[#8892a4]">
            Version:{" "}
            <span className="font-mono text-[#e8eaf0]">
              {health.latest_version}
            </span>
          </p>
        )}
        {health.latest_environment && (
          <p className="text-xs text-[#8892a4]">
            Env:{" "}
            <span className="capitalize text-[#e8eaf0]">
              {health.latest_environment}
            </span>
          </p>
        )}
        {health.last_deployed_at && (
          <p className="text-xs text-[#5a6377]">
            {new Date(health.last_deployed_at).toLocaleDateString()}
          </p>
        )}
        {!health.latest_deployment_id && (
          <p className="text-xs text-[#5a6377] italic">Never deployed</p>
        )}
      </div>
    </motion.div>
  );
}
