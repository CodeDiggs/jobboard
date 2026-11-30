import { useEffect, useState } from "react";

export function useResource<T>(load: (key: string, signal: AbortSignal) => Promise<T>, key: string | null) {
  const [version, setVersion] = useState(0);
  const [result, setResult] = useState<{ key: string; version: number; data?: T; failed?: boolean }>();
  useEffect(() => {
    if (key === null) return;
    const controller = new AbortController();
    load(key, controller.signal).then(data => {
      if (!controller.signal.aborted) setResult({ key, version, data });
    }).catch(() => {
      if (!controller.signal.aborted) setResult({ key, version, failed: true });
    });
    return () => controller.abort();
  }, [key, load, version]);
  const current = result?.key === key && result.version === version ? result : undefined;
  return { data: current?.data, failed: current?.failed, retry: () => setVersion(v => v + 1) };
}
