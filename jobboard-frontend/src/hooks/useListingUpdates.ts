import { createContext, useEffect, useState } from "react";
import { apiRequest, listingEventsUrl } from "../api";

export const ListingUpdates = createContext("");

export function useListingUpdates() {
  const [revision, setRevision] = useState("");
  const [streaming, setStreaming] = useState(false);
  useEffect(() => {
    let stream: EventSource | undefined;
    let request: AbortController | undefined;
    let connected = false;
    let retryStreamAt = 0;
    let retryDelay = 15000;

    async function check() {
      if (document.hidden || connected || request) return;
      const controller = new AbortController();
      request = controller;
      try {
        const result = await apiRequest<{ revision: string }>("/api/listing-version", {
          signal: controller.signal, cache: "no-store",
        });
        if (!controller.signal.aborted && !connected) setRevision(result.revision);
      } catch { /* The next check or a reconnect will catch up. */ }
      finally { if (request === controller) request = undefined; }
    }
    function stop() {
      stream?.close();
      stream = undefined;
      connected = false;
      request?.abort();
      request = undefined;
    }
    function connect() {
      stop();
      if (document.hidden) return;
      setStreaming(false);
      void check();
      if (typeof EventSource === "undefined") return;
      const events = new EventSource(listingEventsUrl, { withCredentials: true });
      stream = events;
      events.onmessage = event => {
        if (stream !== events) return;
        connected = true;
        retryDelay = 15000;
        setStreaming(true);
        setRevision(event.data);
      };
      events.onerror = () => {
        if (stream !== events) return;
        connected = false;
        if (events.readyState === EventSource.CLOSED) {
          retryStreamAt = Date.now() + retryDelay;
          retryDelay = Math.min(retryDelay * 2, 120000);
        }
        setStreaming(false);
        void check();
      };
    }
    connect();
    const timer = window.setInterval(() => {
      if (document.hidden) return;
      // A proxy error or 204 can close EventSource permanently. Keep checking
      // versions while periodically trying a fresh stream on the recovered host.
      if (stream && stream.readyState === EventSource.CLOSED && Date.now() >= retryStreamAt) connect();
      else void check();
    }, 15000);
    document.addEventListener("visibilitychange", connect);
    window.addEventListener("online", connect);
    window.addEventListener("pageshow", connect);
    window.addEventListener("pagehide", stop);
    return () => {
      stop();
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", connect);
      window.removeEventListener("online", connect);
      window.removeEventListener("pageshow", connect);
      window.removeEventListener("pagehide", stop);
    };
  }, []);
  return { revision, streaming };
}
