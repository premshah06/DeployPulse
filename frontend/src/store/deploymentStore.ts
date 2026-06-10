import { create } from "zustand";
import type { Deployment, Alert } from "../types";

interface DeploymentStore {
  liveDeployments: Deployment[];
  recentDeployments: Deployment[];
  alerts: Alert[];
  isConnected: boolean;

  setLiveDeployments: (deployments: Deployment[]) => void;
  setRecentDeployments: (deployments: Deployment[]) => void;
  addAlert: (alert: Alert) => void;
  dismissAlert: (id: string) => void;
  setConnected: (connected: boolean) => void;
}

export const useDeploymentStore = create<DeploymentStore>((set) => ({
  liveDeployments: [],
  recentDeployments: [],
  alerts: [],
  isConnected: false,

  setLiveDeployments: (deployments) => set({ liveDeployments: deployments }),

  setRecentDeployments: (deployments) => set({ recentDeployments: deployments }),

  addAlert: (alert) =>
    set((state) => {
      const next = [alert, ...state.alerts].slice(0, 5);
      return { alerts: next };
    }),

  dismissAlert: (id) =>
    set((state) => ({ alerts: state.alerts.filter((a) => a.id !== id) })),

  setConnected: (connected) => set({ isConnected: connected }),
}));
