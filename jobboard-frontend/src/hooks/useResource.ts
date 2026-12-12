import { useEffect, useRef, useState } from "react";

export function useResource<T>(load: (key: string, signal: AbortSignal) => Promise<T>, key: string | null,
                               liveRevision?: string, retryDelay?: (error: unknown, retry: number) => number | undefined) {
  const [attempt, setAttempt] = useState(0);
  const [result, setResult] = useState<{ key: string; attempt: number; data?: T; failed?: boolean }>();
  const refreshCurrent = useRef<(() => void) | null>(null);
  const lastRevision = useRef(liveRevision);
  const live = liveRevision !== undefined;

  useEffect(() => {
    if (key === null) return;
    const resourceKey = key;
    const controller = new AbortController();
    let timer: number | undefined;
    let retries = 0;
    let fetching = false;
    let refreshPending = false;

    async function refresh() {
      if (fetching) {
        refreshPending = true;
        return;
      }
      window.clearTimeout(timer);
      fetching = true;
      try {
        const data = await load(resourceKey, controller.signal);
        if (!controller.signal.aborted) setResult({ key: resourceKey, attempt, data });
      } catch (error) {
        if (controller.signal.aborted) return;
        setResult(previous => live && previous?.key === resourceKey && previous.data !== undefined
          ? previous : { key: resourceKey, attempt, failed: true });
        const delay = live ? 10000 : retryDelay?.(error, retries++);
        if (delay !== undefined) timer = window.setTimeout(refresh, delay);
      } finally {
        fetching = false;
        if (refreshPending && !controller.signal.aborted) {
          refreshPending = false;
          void refresh();
        }
      }
    }
    refreshCurrent.current = refresh;
    void refresh();
    return () => {
      refreshCurrent.current = null;
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [key, load, attempt, live, retryDelay]);

  useEffect(() => {
    // Catch up once after an in-flight request, even if several publishers updated.
    if (lastRevision.current !== liveRevision) refreshCurrent.current?.();
    lastRevision.current = liveRevision;
  }, [liveRevision]);

  const current = result?.key === key && (live || result.attempt === attempt) ? result : undefined;
  return { data: current?.data, failed: current?.failed, retry: () => setAttempt(v => v + 1) };
}
