import { motion } from "framer-motion";
import { pulseVariants } from "../lib/animations";
import type { DeploymentStatus } from "../types";

const STATUS_CONFIG: Record<
  DeploymentStatus,
  { label: string; classes: string; dot?: string; dotPulses?: boolean }
> = {
  pending: {
    label: "Pending",
    classes: "bg-[#5a6377]/20 text-[#5a6377] border-[#5a6377]/40",
  },
  running: {
    label: "Running",
    classes: "bg-[#4f8ef7]/15 text-[#4f8ef7] border-[#4f8ef7]/40",
    dot: "bg-[#4f8ef7]",
    dotPulses: true,
  },
  success: {
    label: "Success",
    classes: "bg-[#34c77b]/15 text-[#34c77b] border-[#34c77b]/40",
  },
  failed: {
    label: "Failed",
    classes: "bg-[#f74f4f]/15 text-[#f74f4f] border-[#f74f4f]/40",
  },
  rolled_back: {
    label: "Rolled Back",
    classes: "bg-[#f79c4f]/15 text-[#f79c4f] border-[#f79c4f]/40",
  },
  cancelled: {
    label: "Cancelled",
    classes: "bg-[#5a6377]/20 text-[#5a6377] border-[#5a6377]/40",
  },
};

interface Props {
  status: DeploymentStatus;
  className?: string;
}

// Color changes are CSS transitions (0.3s); Framer handles the layout shift
// when the label width changes between statuses.
export function StatusBadge({ status, className = "" }: Props) {
  const config = STATUS_CONFIG[status];

  return (
    <motion.span
      layout
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full border text-xs font-medium transition-colors duration-300 ${config.classes} ${className}`}
    >
      {config.dot && (
        <motion.span
          variants={pulseVariants}
          animate={config.dotPulses ? "pulse" : undefined}
          className={`w-1.5 h-1.5 rounded-full ${config.dot}`}
        />
      )}
      {config.label}
    </motion.span>
  );
}
