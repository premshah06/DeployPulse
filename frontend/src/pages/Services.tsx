import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import { pageVariants, listContainerVariants } from "../lib/animations";
import { ServiceHealthCard } from "../components/ServiceHealth";
import { getServices, getServiceHealth } from "../lib/api";
import type { Service, ServiceHealth } from "../types";

export function Services() {
  const [services, setServices] = useState<Service[]>([]);
  const [healthMap, setHealthMap] = useState<Record<string, ServiceHealth>>({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getServices()
      .then(async (svcs) => {
        setServices(svcs);
        const healthEntries = await Promise.all(
          svcs.map((s) =>
            getServiceHealth(s.id)
              .then((h) => [s.id, h] as [string, ServiceHealth])
              .catch(() => null)
          )
        );
        const map: Record<string, ServiceHealth> = {};
        healthEntries.forEach((entry) => {
          if (entry) map[entry[0]] = entry[1];
        });
        setHealthMap(map);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  return (
    <motion.div
      variants={pageVariants}
      initial="initial"
      animate="animate"
      exit="exit"
      className="space-y-5"
    >
      <h1 className="text-xl font-bold text-[#e8eaf0]">Service Registry</h1>

      {loading ? (
        <div className="text-sm text-[#5a6377] text-center py-8">Loading services...</div>
      ) : services.length === 0 ? (
        <div className="bg-[#1a1d27] rounded-xl border border-[#2a2f45] p-8 text-center">
          <p className="text-[#5a6377] text-sm">
            No services registered yet. They appear automatically when the first deployment webhook arrives.
          </p>
        </div>
      ) : (
        <motion.div
          variants={listContainerVariants}
          initial="initial"
          animate="animate"
          className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4"
        >
          {services.map((service) => {
            const health = healthMap[service.id];
            if (!health) return null;
            return (
              <ServiceHealthCard key={service.id} health={health} />
            );
          })}
        </motion.div>
      )}
    </motion.div>
  );
}
