import { useEffect, useState, useRef } from "react";
import { motion, useAnimationControls } from "framer-motion";
import type { Variants } from "framer-motion";
import {
  cardVariants,
  statusChangedVariants,
  failedShakeVariants,
  successFlashVariants,
} from "../lib/animations";
import { StatusBadge } from "./StatusBadge";
import { ProgressRing, ringColor } from "./ProgressRing";
import type { Deployment } from "../types";

const TERMINAL = new Set(["success", "failed", "rolled_back", "cancelled"]);

function useDurationTimer(startedAt: string, status: string, completedAt: string | null) {
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    if (TERMINAL.has(status)) {
      const end = completedAt ? new Date(completedAt).getTime() : Date.now();
      setElapsed(Math.max(0, (end - new Date(startedAt).getTime()) / 1000));
      return;
    }
    const update = () => {
      setElapsed(Math.max(0, (Date.now() - new Date(startedAt).getTime()) / 1000));
    };
    update();
    const id = setInterval(update, 1000);
    return () => clearInterval(id);
  }, [startedAt, status, completedAt]);

  const mm = String(Math.floor(elapsed / 60)).padStart(2, "0");
  const ss = String(Math.floor(elapsed % 60)).padStart(2, "0");
  return `${mm}:${ss}`;
}

const ENV_BADGE: Record<string, string> = {
  production: "text-[#f79c4f] bg-[#f79c4f]/10",
  staging: "text-[#4f8ef7] bg-[#4f8ef7]/10",
  development: "text-[#34c77b] bg-[#34c77b]/10",
};

// Shake (x) and flash (boxShadow) animate different properties, so they can
// share one element; the boxShadow doubles as the card border.
const effectVariants: Variants = {
  idle: { x: 0, boxShadow: "0 0 0 1px #2a2f45" },
  shake: failedShakeVariants.shake,
  flash: successFlashVariants.flash,
};

interface Props {
  deployment: Deployment;
  isNew?: boolean;
}

export function DeploymentCard({ deployment, isNew = true }: Props) {
  const timer = useDurationTimer(
    deployment.started_at,
    deployment.status,
    deployment.completed_at
  );

  const effectControls = useAnimationControls();
  const statusControls = useAnimationControls();
  const prevStatus = useRef(deployment.status);

  useEffect(() => {
    if (prevStatus.current === deployment.status) return;
    prevStatus.current = deployment.status;
    statusControls.start("changed");
    if (deployment.status === "failed") {
      effectControls.start("shake");
    } else if (deployment.status === "success") {
      effectControls.start("flash");
    }
  }, [deployment.status, effectControls, statusControls]);

  const fraction =
    deployment.instance_count > 0
      ? Math.min(1, deployment.instances_updated / deployment.instance_count)
      : 0;
  const barColor = ringColor(fraction * 100);

  const timerColor =
    deployment.status === "success"
      ? "text-[#34c77b]"
      : deployment.status === "failed"
      ? "text-[#f74f4f]"
      : "text-[#e8eaf0]";

  return (
    <motion.div
      variants={cardVariants}
      initial={isNew ? "initial" : false}
      animate="animate"
      exit="exit"
      layout
    >
      <motion.div
        variants={effectVariants}
        initial="idle"
        animate={effectControls}
        className="rounded-xl bg-[#1a1d27] p-4"
        style={{ boxShadow: "0 0 0 1px #2a2f45" }}
      >
        {/* Header: service + version | status */}
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <div className="flex items-baseline gap-2 flex-wrap">
              <span className="text-sm font-semibold text-[#e8eaf0] truncate">
                {deployment.service_name || "Unknown Service"}
              </span>
              <span className="font-mono text-xs text-[#8892a4]">
                v{deployment.version}
              </span>
            </div>
            <div className="flex items-center gap-2 mt-1.5">
              <span
                className={`text-xs px-1.5 py-0.5 rounded font-mono ${
                  ENV_BADGE[deployment.environment] || "text-[#8892a4] bg-[#2a2f45]"
                }`}
              >
                {deployment.environment}
              </span>
              {deployment.triggered_by && (
                <span className="text-xs text-[#5a6377]">
                  {deployment.triggered_by}
                </span>
              )}
            </div>
          </div>
          <motion.div
            variants={statusChangedVariants}
            initial="idle"
            animate={statusControls}
            className="flex-shrink-0"
          >
            <StatusBadge status={deployment.status} />
          </motion.div>
        </div>

        {/* Body: ring + instances + timer, then progress bar */}
        <div className="mt-3 pt-3 border-t border-[#2a2f45]/50">
          <div className="flex items-center gap-3">
            <ProgressRing
              current={deployment.instances_updated}
              total={deployment.instance_count}
              size={48}
            />
            <span className="text-xs text-[#8892a4]">
              {deployment.instances_updated}/{deployment.instance_count} instances
            </span>
            <span className={`ml-auto font-mono text-sm ${timerColor} transition-colors duration-300`}>
              {timer}
            </span>
          </div>
          <div className="mt-3 h-1 bg-[#2a2f45] rounded-full overflow-hidden">
            <motion.div
              className="h-full rounded-full"
              initial={{ width: 0 }}
              animate={{
                width: `${fraction * 100}%`,
                backgroundColor: barColor,
              }}
              transition={{ duration: 0.4, ease: "easeOut" }}
            />
          </div>
        </div>
      </motion.div>
    </motion.div>
  );
}
