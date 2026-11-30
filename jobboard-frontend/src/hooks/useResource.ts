import { useEffect, useState } from "react";

export function useResource<T>(load: (key: string, signal: AbortSignal) => Promise<T>, key: string | null,
                               liveRevision?: string) {
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState<{ key: string; attempt: number; data?: T; failed?: boolean }>();
  useEffect(() => {
    if (key === null) return;
    const controller = new AbortController();
    let timer: number | undefined;
    const resourceKey = key;
    function refresh() {
      load(resourceKey, controller.signal).then(data => {
        if (!controller.signal.aborted) setResult({ key: resourceKey, attempt, data });
      }).catch(() => {
        if (controller.signal.aborted) return;
        setResult(previous => liveRevision !== undefined && previous?.key === resourceKey && previous.data !== undefined
          ? previous : { key: resourceKey, attempt, failed: true });
        if (liveRevision !== undefined) timer = window.setTimeout(refresh, 10000);
      });
    }
    refresh();
    return () => { controller.abort(); window.clearTimeout(timer); };
  }, [key, load, attempt, liveRevision]);
  const current = result?.key === key && (liveRevision !== undefined || result.attempt === attempt) ? result : undefined;
  return { data: current?.data, failed: current?.failed, retry: () => setAttempt(v => v + 1) };
}
