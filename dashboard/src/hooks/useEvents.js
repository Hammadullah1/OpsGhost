import { useEffect, useState, useCallback } from "react";

// Polls /events every 2s — the live agent activity + financial + incident + report feed.
export function useEvents(intervalMs = 2000) {
  const [data, setData] = useState({
    events: [], status: {}, financial: null, report: null, incident: null, history: [],
  });
  const [connected, setConnected] = useState(false);

  const poll = useCallback(async () => {
    try {
      const res = await fetch("/events");
      const json = await res.json();
      setData(json);
      setConnected(true);
    } catch {
      setConnected(false);
    }
  }, []);

  useEffect(() => {
    poll();
    const id = setInterval(poll, intervalMs);
    return () => clearInterval(id);
  }, [poll, intervalMs]);

  return { ...data, connected, refetch: poll };
}

export async function postAction(path) {
  await fetch(path, { method: "POST" });
}
