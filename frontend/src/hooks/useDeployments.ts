import { useEffect, useRef } from "react";
import { getSocket } from "../lib/socket";
import { getDeployments } from "../lib/api";
import { useDeploymentStore } from "../store/deploymentStore";
import type { Deployment } from "../types";

export function useDeployments() {
  const { liveDeployments, recentDeployments, isConnected, setLiveDeployments, setRecentDeployments, setConnected } =
    useDeploymentStore();
  const fetchedRef = useRef(false);

  useEffect(() => {
    // Load initial historical data once
    if (!fetchedRef.current) {
      fetchedRef.current = true;
      getDeployments({ limit: 20 })
        .then(setRecentDeployments)
        .catch(console.error);
    }

    const socket = getSocket();

    socket.on("connect", () => setConnected(true));
    socket.on("disconnect", () => setConnected(false));
    socket.on("live_deployments", (data: { deployments: Deployment[] }) => {
      setLiveDeployments(data.deployments);
    });

    return () => {
      socket.off("connect");
      socket.off("disconnect");
      socket.off("live_deployments");
    };
  }, [setLiveDeployments, setRecentDeployments, setConnected]);

  return { liveDeployments, recentDeployments, isConnected };
}
