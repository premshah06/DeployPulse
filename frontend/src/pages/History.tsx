import { useState, useEffect, Fragment } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  pageVariants,
  listContainerVariants,
  listItemVariants,
  accordionVariants,
} from "../lib/animations";
import { StatusBadge } from "../components/StatusBadge";
import { getDeployments, getDeployment } from "../lib/api";
import type { Deployment, DeploymentDetail } from "../types";

function ExpandedDetail({ deploymentId }: { deploymentId: string }) {
  const [detail, setDetail] = useState<DeploymentDetail | null>(null);

  useEffect(() => {
    getDeployment(deploymentId).then(setDetail).catch(console.error);
  }, [deploymentId]);

  return (
    <motion.div
      variants={accordionVariants}
      initial="collapsed"
      animate="expanded"
      exit="collapsed"
      className="overflow-hidden"
    >
      <div className="px-4 py-3 bg-[#15181f]">
        {!detail ? (
          <p className="text-xs text-[#5a6377]">Loading events...</p>
        ) : (
          <div className="space-y-2">
            <div className="flex items-center gap-4 text-xs text-[#8892a4]">
              <span className="font-mono">{detail.id}</span>
              {detail.triggered_by && <span>triggered by {detail.triggered_by}</span>}
              <span>
                {detail.instances_updated}/{detail.instance_count} instances
              </span>
            </div>
            {detail.events.length === 0 ? (
              <p className="text-xs text-[#5a6377]">No events recorded</p>
            ) : (
              <ol className="space-y-1">
                {detail.events.map((event) => (
                  <li key={event.id} className="flex items-center gap-3 text-xs">
                    <span className="font-mono text-[#5a6377] flex-shrink-0">
                      {new Date(event.timestamp).toLocaleTimeString()}
                    </span>
                    <span className="text-[#4f8ef7] font-medium">{event.event_type}</span>
                    {event.payload && (
                      <span className="text-[#5a6377] font-mono truncate">{event.payload}</span>
                    )}
                  </li>
                ))}
              </ol>
            )}
          </div>
        )}
      </div>
    </motion.div>
  );
}

export function History() {
  const [envFilter, setEnvFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [search, setSearch] = useState("");
  const [deployments, setDeployments] = useState<Deployment[]>([]);
  const [loading, setLoading] = useState(true);
  const [expanded, setExpanded] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    getDeployments({
      environment: envFilter || undefined,
      status: statusFilter || undefined,
      limit: 100,
    })
      .then(setDeployments)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [envFilter, statusFilter]);

  const filtered = deployments.filter((d) => {
    if (!search) return true;
    return (
      (d.service_name || "").toLowerCase().includes(search.toLowerCase()) ||
      d.version.toLowerCase().includes(search.toLowerCase()) ||
      d.id.includes(search)
    );
  });

  return (
    <motion.div
      variants={pageVariants}
      initial="initial"
      animate="animate"
      exit="exit"
      className="space-y-5"
    >
      <h1 className="text-xl font-bold text-[#e8eaf0]">Deployment History</h1>

      {/* Filters */}
      <div className="flex flex-wrap gap-3">
        <input
          type="text"
          placeholder="Search service, version, ID..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="bg-[#1a1d27] border border-[#2a2f45] rounded-lg px-3 py-2 text-sm text-[#e8eaf0] placeholder-[#5a6377] focus:outline-none focus:border-[#4f8ef7] w-64"
        />
        <select
          value={envFilter}
          onChange={(e) => setEnvFilter(e.target.value)}
          className="bg-[#1a1d27] border border-[#2a2f45] rounded-lg px-3 py-2 text-sm text-[#e8eaf0] focus:outline-none focus:border-[#4f8ef7]"
        >
          <option value="">All Environments</option>
          <option value="production">Production</option>
          <option value="staging">Staging</option>
          <option value="development">Development</option>
        </select>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="bg-[#1a1d27] border border-[#2a2f45] rounded-lg px-3 py-2 text-sm text-[#e8eaf0] focus:outline-none focus:border-[#4f8ef7]"
        >
          <option value="">All Statuses</option>
          <option value="success">Success</option>
          <option value="failed">Failed</option>
          <option value="running">Running</option>
          <option value="rolled_back">Rolled Back</option>
        </select>
      </div>

      <div className="bg-[#1a1d27] rounded-xl border border-[#2a2f45] overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-sm text-[#5a6377]">Loading...</div>
        ) : filtered.length === 0 ? (
          <div className="p-8 text-center text-sm text-[#5a6377]">No deployments found</div>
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
            <motion.tbody variants={listContainerVariants} initial="initial" animate="animate">
              {filtered.map((d) => (
                <Fragment key={d.id}>
                  <motion.tr
                    variants={listItemVariants}
                    onClick={() => setExpanded(expanded === d.id ? null : d.id)}
                    className="border-b border-[#2a2f45]/50 hover:bg-[#21253a] cursor-pointer transition-colors"
                  >
                    <td className="py-3 px-4 text-[#e8eaf0] font-medium">{d.service_name}</td>
                    <td className="py-3 px-4 font-mono text-xs text-[#8892a4]">{d.version}</td>
                    <td className="py-3 px-4 text-xs capitalize text-[#8892a4]">{d.environment}</td>
                    <td className="py-3 px-4"><StatusBadge status={d.status} /></td>
                    <td className="py-3 px-4 font-mono text-xs text-[#8892a4]">
                      {d.duration_seconds ? `${d.duration_seconds.toFixed(0)}s` : "—"}
                    </td>
                    <td className="py-3 px-4 text-xs text-[#5a6377]">
                      {new Date(d.started_at).toLocaleString()}
                    </td>
                  </motion.tr>
                  <tr>
                    <td colSpan={6} className="p-0">
                      <AnimatePresence initial={false}>
                        {expanded === d.id && <ExpandedDetail deploymentId={d.id} />}
                      </AnimatePresence>
                    </td>
                  </tr>
                </Fragment>
              ))}
            </motion.tbody>
          </table>
        )}
      </div>
    </motion.div>
  );
}
