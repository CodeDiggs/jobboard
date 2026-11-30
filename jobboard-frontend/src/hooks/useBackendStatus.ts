import { useEffect, useState } from "react";
import { apiRequest } from "../api";

export function useBackendStatus() {
  const [status, setStatus] = useState<{ online: boolean | null; publicPreview: boolean | null }>({ online: null, publicPreview: null });
  useEffect(() => {
    const controller = new AbortController();
    async function check() {
      try {
        const health = await apiRequest<{ status: string; public_preview?: boolean }>("/health", { signal: controller.signal });
        if (!controller.signal.aborted) setStatus({ online: health.status === "ok", publicPreview: !!health.public_preview });
      } catch {
        if (!controller.signal.aborted) setStatus(previous => ({ ...previous, online: false }));
      }
    }
    void check();
    const timer = window.setInterval(check, 30000);
    return () => { controller.abort(); window.clearInterval(timer); };
  }, []);
  return status;
}
