import { useEffect, useState } from "react";
import { apiRequest } from "../api";

export function useBackendStatus() {
  const [online, setOnline] = useState<boolean | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    async function check() {
      try {
        const health = await apiRequest<{ status: string }>("/health", { signal: controller.signal });
        if (!controller.signal.aborted) setOnline(health.status === "ok");
      } catch {
        if (!controller.signal.aborted) setOnline(false);
      }
    }
    void check();
    const timer = window.setInterval(check, 30000);
    return () => { controller.abort(); window.clearInterval(timer); };
  }, []);
  return online;
}
