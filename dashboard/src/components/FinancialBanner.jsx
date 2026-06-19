import React, { useEffect, useRef, useState } from "react";

// The demo's jaw-drop element. Normally grey (Rs.0 at risk). When the Financial Impact agent
// publishes numbers, it turns red and the revenue-at-risk counts UP in real time + a duration
// timer ticks. When the incident resolves, it turns green and freezes on "loss prevented".
const fmt = (n) => "Rs." + Math.round(n || 0).toLocaleString();

export default function FinancialBanner({ financial }) {
  const [riskNow, setRiskNow] = useState(0);
  const [elapsed, setElapsed] = useState(0);
  const startRef = useRef(null);

  const active = financial && !financial.resolved;
  const resolved = financial && financial.resolved;

  useEffect(() => {
    if (!financial) {
      setRiskNow(0);
      setElapsed(0);
      startRef.current = null;
      return;
    }
    if (financial.started_at && !startRef.current) {
      startRef.current = new Date(financial.started_at).getTime();
    }
  }, [financial]);

  // Live counters while active
  useEffect(() => {
    if (!active) return;
    const lossPerSec = (financial.loss_per_hour || 0) / 3600;
    const base = financial.revenue_at_risk || 0;
    const tick = () => {
      const secs = startRef.current ? (Date.now() - startRef.current) / 1000 : 0;
      setElapsed(Math.max(0, Math.floor(secs)));
      setRiskNow(base + lossPerSec * secs);
    };
    tick();
    const id = setInterval(tick, 250);
    return () => clearInterval(id);
  }, [active, financial]);

  const dur = (s) => {
    const h = String(Math.floor(s / 3600)).padStart(2, "0");
    const m = String(Math.floor((s % 3600) / 60)).padStart(2, "0");
    const sec = String(s % 60).padStart(2, "0");
    return `${h}:${m}:${sec}`;
  };

  if (!financial) {
    return (
      <div className="rounded-xl bg-slate-800/60 ring-1 ring-slate-700 px-5 py-4 text-slate-400">
        Rs.0 at risk · OpsGhost is watching.
      </div>
    );
  }

  if (resolved) {
    return (
      <div className="rounded-xl bg-emerald-500/15 ring-2 ring-emerald-400 px-5 py-4 text-emerald-200 font-semibold">
        ✓ INCIDENT RESOLVED — Total loss prevented: {fmt(financial.loss_prevented)} · Duration: {financial.duration || dur(elapsed)}
      </div>
    );
  }

  return (
    <div className="rounded-xl bg-red-600/20 ring-2 ring-red-500 px-5 py-4 text-red-100 font-semibold flex flex-wrap gap-x-6 gap-y-1 items-center">
      <span className="text-red-300">⚠ ACTIVE INCIDENT</span>
      <span>Revenue at risk: <span className="text-white tabular-nums">{fmt(riskNow)}</span></span>
      <span>Losing {fmt(financial.loss_per_hour)} / hour</span>
      <span>Projected 24h: {fmt(financial.projected_24h_loss)}</span>
      <span className="tabular-nums">Duration: {dur(elapsed)}</span>
    </div>
  );
}
