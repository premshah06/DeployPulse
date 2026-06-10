import { motion, AnimatePresence, useMotionValue, useTransform, animate } from "framer-motion";
import { useEffect } from "react";
import {
  pageVariants,
  listContainerVariants,
  listItemVariants,
  statCardVariants,
  pulseVariants,
} from "../lib/animations";
import { useDeployments } from "../hooks/useDeployments";
import { useMetrics } from "../hooks/useMetrics";
import { DeploymentCard } from "../components/DeploymentCard";
import { StatusBadge } from "../components/StatusBadge";

function AnimatedNumber({ value, suffix = "" }: { value: number; suffix?: string }) {
  const count = useMotionValue(0);
  const rounded = useTransform(count, (v) => `${Math.round(v).toLocaleString()}${suffix}`);

  useEffect(() => {
    const controls = animate(count, value, { duration: 0.8, ease: "easeOut" });
    return controls.stop;
  }, [value, count]);

  return <motion.span>{rounded}</motion.span>;
}

function StatCard({
  label,
  value,
  suffix = "",
  color = "text-[#e8eaf0]",
}: {
  label: string;
  value: number;
  suffix?: string;
  color?: string;
}) {
  return (
    <motion.div
      variants={statCardVariants}
      className="bg-[#1a1d27] rounded-xl border border-[#2a2f45] p-5"
    >
      <p className="text-xs text-[#8892a4] uppercase tracking-wider mb-2">{label}</p>
      <p className={`text-3xl font-bold ${color} transition-colors duration-300`}>
        <AnimatedNumber value={value} suffix={suffix} />
      </p>
    </motion.div>
  );
}

export function Dashboard() {
  const { liveDeployments, recentDeployments, isConnected } = useDeployments();
  const { metrics, error } = useMetrics();

  return (
    <motion.div
      variants={pageVariants}
      initial="initial"
      animate="animate"
      exit="exit"
      className="space-y-6"
    >
      {/* Connection status */}
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold text-[#e8eaf0]">Live Overview</h1>
        <div className="flex items-center gap-2">
          <motion.div
            className={`w-2 h-2 rounded-full transition-colors duration-300 ${
              isConnected ? "bg-[#34c77b]" : "bg-[#f74f4f]"
            }`}
            variants={pulseVariants}
            animate={isConnected ? "pulse" : undefined}
          />
          <span className="text-xs text-[#8892a4]">
            {isConnected ? "Connected" : "Disconnected"}
          </span>
        </div>
      </div>

      <AnimatePresence>
        {error && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.25 }}
            className="bg-[#f74f4f1a] border border-[#f74f4f] rounded-lg p-3 text-sm text-[#f74f4f] overflow-hidden"
          >
            API connection error: {error}
          </motion.div>
        )}
      </AnimatePresence>

      {/* Stat cards */}
      <motion.div
        variants={listContainerVariants}
        initial="initial"
        animate="animate"
        className="grid grid-cols-2 lg:grid-cols-4 gap-4"
      >
        <StatCard
          label="Total Today"
          value={metrics?.total_today ?? 0}
          color="text-[#e8eaf0]"
        />
        <StatCard
          label="In Progress"
          value={metrics?.in_progress ?? 0}
          color="text-[#4f8ef7]"
        />
        <StatCard
          label="Failed (24h)"
          value={metrics?.failures_24h ?? 0}
          color={
            (metrics?.failures_24h ?? 0) > 0 ? "text-[#f74f4f]" : "text-[#e8eaf0]"
          }
        />
        <StatCard
          label="Avg Duration (7d)"
          value={Math.round(metrics?.avg_duration_7d ?? 0)}
          suffix="s"
          color="text-[#8892a4]"
        />
      </motion.div>

      {/* Live deployments */}
      <section>
        <h2 className="text-sm font-semibold text-[#8892a4] uppercase tracking-wider mb-3">
          Live Deployments
        </h2>
        <AnimatePresence mode="wait">
          {liveDeployments.length === 0 ? (
            <motion.div
              key="empty"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0, transition: { duration: 0.15 } }}
              transition={{ duration: 0.25 }}
              className="bg-[#1a1d27] rounded-xl border border-[#2a2f45] p-8 text-center"
            >
              <p className="text-[#5a6377] text-sm">
                {isConnected
                  ? "No active deployments"
                  : "Waiting for connection..."}
              </p>
            </motion.div>
          ) : (
            <motion.div
              key="list"
              className="grid gap-3"
              variants={listContainerVariants}
              initial="initial"
              animate="animate"
            >
              <AnimatePresence mode="popLayout">
                {liveDeployments.map((d) => (
                  <DeploymentCard key={d.id} deployment={d} />
                ))}
              </AnimatePresence>
            </motion.div>
          )}
        </AnimatePresence>
      </section>

      {/* Recent deployments table */}
      <section>
        <h2 className="text-sm font-semibold text-[#8892a4] uppercase tracking-wider mb-3">
          Recent Deployments
        </h2>
        <div className="bg-[#1a1d27] rounded-xl border border-[#2a2f45] overflow-hidden">
          {recentDeployments.length === 0 ? (
            <div className="p-8 text-center text-sm text-[#5a6377]">
              No deployment history yet
            </div>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-[#2a2f45]">
                  <th className="text-left py-3 px-4 text-xs text-[#8892a4] font-medium uppercase">Service</th>
                  <th className="text-left py-3 px-4 text-xs text-[#8892a4] font-medium uppercase">Version</th>
                  <th className="text-left py-3 px-4 text-xs text-[#8892a4] font-medium uppercase">Env</th>
                  <th className="text-left py-3 px-4 text-xs text-[#8892a4] font-medium uppercase">Status</th>
                  <th className="text-left py-3 px-4 text-xs text-[#8892a4] font-medium uppercase">Duration</th>
                  <th className="text-left py-3 px-4 text-xs text-[#8892a4] font-medium uppercase">Started</th>
                </tr>
              </thead>
              <motion.tbody
                variants={listContainerVariants}
                initial="initial"
                animate="animate"
              >
                <AnimatePresence>
                  {recentDeployments.map((d) => (
                    <motion.tr
                      key={d.id}
                      variants={listItemVariants}
                      exit="exit"
                      className="border-b border-[#2a2f45]/50 hover:bg-[#21253a] transition-colors"
                    >
                      <td className="py-3 px-4 text-[#e8eaf0] font-medium">{d.service_name}</td>
                      <td className="py-3 px-4 font-mono text-xs text-[#8892a4]">{d.version}</td>
                      <td className="py-3 px-4 text-xs capitalize text-[#8892a4]">{d.environment}</td>
                      <td className="py-3 px-4">
                        <StatusBadge status={d.status} />
                      </td>
                      <td className="py-3 px-4 font-mono text-xs text-[#8892a4]">
                        {d.duration_seconds ? `${d.duration_seconds.toFixed(0)}s` : "—"}
                      </td>
                      <td className="py-3 px-4 text-xs text-[#5a6377]">
                        {new Date(d.started_at).toLocaleString()}
                      </td>
                    </motion.tr>
                  ))}
                </AnimatePresence>
              </motion.tbody>
            </table>
          )}
        </div>
      </section>
    </motion.div>
  );
}
