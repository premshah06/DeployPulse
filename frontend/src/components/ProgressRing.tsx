import { motion } from "framer-motion";

interface Props {
  current: number;
  total: number;
  size?: number;
  strokeWidth?: number;
}

export function ringColor(pct: number): string {
  if (pct >= 100) return "#34c77b";
  if (pct >= 34 && pct <= 66) return "#f79c4f";
  return "#4f8ef7";
}

export function ProgressRing({
  current,
  total,
  size = 48,
  strokeWidth = 4,
}: Props) {
  const radius = size / 2 - strokeWidth;
  const circumference = 2 * Math.PI * radius;
  const fraction = total > 0 ? Math.min(1, Math.max(0, current / total)) : 0;
  const targetOffset = circumference * (1 - fraction);
  const color = ringColor(fraction * 100);

  return (
    <div className="relative" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        {/* Track */}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="#2a2f45"
          strokeWidth={strokeWidth}
        />
        {/* Progress — both fill amount and color animate */}
        <motion.circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={circumference}
          initial={{ strokeDashoffset: circumference, stroke: color }}
          animate={{ strokeDashoffset: targetOffset, stroke: color }}
          transition={{ duration: 0.5, ease: "easeOut" }}
        />
      </svg>
      <span className="absolute inset-0 flex items-center justify-center font-mono text-[10px] text-[#8892a4]">
        {current}/{total}
      </span>
    </div>
  );
}
