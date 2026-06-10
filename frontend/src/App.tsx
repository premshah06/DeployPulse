import { AnimatePresence, motion } from "framer-motion";
import { Link, Routes, Route, useLocation } from "react-router-dom";
import { Dashboard } from "./pages/Dashboard";
import { History } from "./pages/History";
import { Services } from "./pages/Services";
import { Anomalies } from "./pages/Anomalies";
import { AlertToastStack } from "./components/AlertToast";
import { useAlerts } from "./hooks/useAlerts";

const NAV_ITEMS: { path: string; label: string; icon: string }[] = [
  { path: "/", label: "Dashboard", icon: "▣" },
  { path: "/history", label: "History", icon: "≡" },
  { path: "/services", label: "Services", icon: "◈" },
  { path: "/anomalies", label: "Anomalies", icon: "⚡" },
];

function Sidebar() {
  const location = useLocation();

  return (
    <nav className="w-[220px] flex-shrink-0 bg-[#1a1d27] border-r border-[#2a2f45] flex flex-col">
      <div className="px-5 py-5 border-b border-[#2a2f45]">
        <div className="flex items-center gap-2">
          <motion.div
            className="w-6 h-6 rounded bg-[#4f8ef7] flex items-center justify-center text-white text-xs font-bold"
            animate={{ rotate: [0, 5, -5, 0] }}
            transition={{ repeat: Infinity, duration: 4, ease: "easeInOut" }}
          >
            DP
          </motion.div>
          <span className="font-bold text-[#e8eaf0] text-sm">DeployPulse</span>
        </div>
      </div>

      <div className="flex-1 px-3 py-4 space-y-1">
        {NAV_ITEMS.map((item) => {
          const isActive = location.pathname === item.path;
          return (
            <Link key={item.path} to={item.path} className="block">
              <div className="relative px-3 py-2.5 rounded-lg text-sm">
                {isActive && (
                  <motion.div
                    layoutId="nav-active-pill"
                    className="absolute inset-0 rounded-lg bg-[#21253a]"
                    transition={{ type: "spring", stiffness: 380, damping: 30 }}
                  />
                )}
                <span
                  className={`relative z-10 flex items-center gap-2.5 transition-colors duration-300 ${
                    isActive ? "text-[#4f8ef7]" : "text-[#8892a4] hover:text-[#e8eaf0]"
                  }`}
                >
                  <span className="text-base w-4">{item.icon}</span>
                  {item.label}
                </span>
              </div>
            </Link>
          );
        })}
      </div>

      <div className="px-5 py-4 border-t border-[#2a2f45]">
        <p className="text-[10px] text-[#5a6377]">DeployPulse v1.0.0</p>
      </div>
    </nav>
  );
}

export default function App() {
  const location = useLocation();
  useAlerts(); // wire up global alert subscription

  return (
    <div className="flex h-screen bg-[#0f1117] text-[#e8eaf0] font-sans">
      <Sidebar />
      <main className="flex-1 overflow-auto p-8">
        <AnimatePresence mode="wait">
          <Routes location={location} key={location.pathname}>
            <Route path="/" element={<Dashboard />} />
            <Route path="/history" element={<History />} />
            <Route path="/services" element={<Services />} />
            <Route path="/anomalies" element={<Anomalies />} />
          </Routes>
        </AnimatePresence>
      </main>
      <AlertToastStack />
    </div>
  );
}
