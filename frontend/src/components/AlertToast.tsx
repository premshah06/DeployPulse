import { AnimatePresence, motion } from "framer-motion";
import { toastVariants } from "../lib/animations";
import { useDeploymentStore } from "../store/deploymentStore";
import type { Alert } from "../types";

const SEVERITY: Record<string, { border: string; dot: string; bar: string }> = {
  critical: { border: "border-l-[#f74f4f]", dot: "bg-[#f74f4f]", bar: "bg-[#f74f4f]" },
  high: { border: "border-l-[#f74f4f]", dot: "bg-[#f74f4f]", bar: "bg-[#f74f4f]" },
  medium: { border: "border-l-[#f79c4f]", dot: "bg-[#f79c4f]", bar: "bg-[#f79c4f]" },
  low: { border: "border-l-[#4f8ef7]", dot: "bg-[#4f8ef7]", bar: "bg-[#4f8ef7]" },
};

function Toast({ alert, onDismiss }: { alert: Alert; onDismiss: () => void }) {
  const severity = SEVERITY[alert.severity] || SEVERITY.low;

  return (
    <motion.div
      layout
      variants={toastVariants}
      initial="initial"
      animate="animate"
      exit="exit"
      className={`w-80 rounded-lg bg-[#1a1d27] border border-[#2a2f45] border-l-4 ${severity.border} p-3 shadow-xl`}
    >
      <div className="flex items-center gap-2">
        <span className={`w-2 h-2 rounded-full flex-shrink-0 ${severity.dot}`} />
        <p className="flex-1 text-xs font-semibold text-[#e8eaf0] uppercase tracking-wide truncate">
          {alert.alert_type}
        </p>
        <button
          onClick={onDismiss}
          className="text-[#5a6377] hover:text-[#e8eaf0] transition-colors flex-shrink-0 leading-none"
        >
          ×
        </button>
      </div>
      <p className="text-sm text-[#8892a4] mt-1 line-clamp-2">{alert.message}</p>
      {/* Progress bar depletes over 5s, then auto-dismisses */}
      <div className="mt-2 h-0.5 bg-[#2a2f45] rounded-full overflow-hidden">
        <motion.div
          className={`h-full rounded-full ${severity.bar}`}
          initial={{ width: "100%" }}
          animate={{ width: "0%" }}
          transition={{ duration: 5, ease: "linear" }}
          onAnimationComplete={onDismiss}
        />
      </div>
    </motion.div>
  );
}

export function AlertToastStack() {
  const { alerts, dismissAlert } = useDeploymentStore();

  return (
    <div className="fixed bottom-4 right-4 z-50 flex flex-col gap-2">
      <AnimatePresence mode="sync">
        {alerts.map((alert) => (
          <Toast
            key={alert.id}
            alert={alert}
            onDismiss={() => dismissAlert(alert.id)}
          />
        ))}
      </AnimatePresence>
    </div>
  );
}
