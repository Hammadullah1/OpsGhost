import { useEffect, useState, useCallback } from "react";

// Polls a business's /dashboard payload every 5s (business info + health metrics + history).
// Falls back to /events when no business id is given (demo single-tenant mode).
export function useDashboard(businessId, intervalMs = 5000) {
  const [data, setData] = useState({ business: null, health: null, history: [] });

  const poll = useCallback(async () => {
    try {
      const url = businessId ? `/businesses/${businessId}/dashboard` : "/events";
      const res = await fetch(url);
      setData(await res.json());
    } catch {
      /* keep last value */
    }
  }, [businessId]);

  useEffect(() => {
    poll();
    const id = setInterval(poll, intervalMs);
    return () => clearInterval(id);
  }, [poll, intervalMs]);

  return data;
}

export function useStats(intervalMs = 5000) {
  const [stats, setStats] = useState({
    businesses_monitored: 0, protected_this_week: 0, incidents_resolved: 0,
  });
  useEffect(() => {
    const poll = async () => {
      try {
        const res = await fetch("/stats");
        setStats(await res.json());
      } catch { /* ignore */ }
    };
    poll();
    const id = setInterval(poll, intervalMs);
    return () => clearInterval(id);
  }, [intervalMs]);
  return stats;
}
