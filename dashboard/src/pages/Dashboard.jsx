import React from "react";
import { useParams } from "react-router-dom";
import AgentCard, { AGENTS } from "../components/AgentCard";
import EventFeed from "../components/EventFeed";
import FinancialBanner from "../components/FinancialBanner";
import IncidentPanel from "../components/IncidentPanel";
import HealthMetrics from "../components/HealthMetrics";
import IncidentHistory from "../components/IncidentHistory";
import { useEvents, postAction } from "../hooks/useEvents";
import { useDashboard } from "../hooks/useDashboard";

// Screen 3 — the live operations dashboard the judges watch.
export default function Dashboard() {
  const { businessId } = useParams();
  const live = useEvents(2000);          // events, status, financial, incident, report, history
  const dash = useDashboard(businessId, 5000); // business + health metrics

  const business = dash.business;
  const incidentActive = live.financial && !live.financial.resolved;
  const lastScan = [...live.events].reverse().find((e) => e.agent === "watchdog" && e.message.includes("Scanning"));

  return (
    <div className="min-h-screen text-slate-100 px-6 py-5 max-w-6xl mx-auto">
      {/* Top bar */}
      <header className="flex items-center justify-between flex-wrap gap-3">
        <div className="flex items-center gap-3">
          <span className="font-bold text-xl">👻 Ops<span className="text-cyan-400">Ghost</span></span>
          <span className="text-slate-400 text-sm">Monitoring: {business?.name || "Ahmed's Electronics"}</span>
        </div>
        <div className="flex items-center gap-2 text-sm">
          <span className={`h-2.5 w-2.5 rounded-full ${incidentActive ? "bg-red-500 working-glow" : "bg-emerald-400"}`} />
          <span className={incidentActive ? "text-red-300" : "text-emerald-300"}>
            {incidentActive ? "INCIDENT ACTIVE" : "All systems normal"}
          </span>
          <span className="text-slate-500 ml-3">{lastScan ? `Last scan: ${new Date(lastScan.ts).toLocaleTimeString()}` : "—"}</span>
          <span className={`ml-3 text-xs font-mono px-2 py-1 rounded ${live.connected ? "bg-emerald-700" : "bg-red-700"}`}>
            {live.connected ? "● live" : "● offline"}
          </span>
        </div>
      </header>

      {/* Row 1 — Financial banner */}
      <div className="mt-5"><FinancialBanner financial={live.financial} /></div>

      {/* Row 2 — 6 agent cards */}
      <div className="mt-5 grid grid-cols-3 md:grid-cols-6 gap-3">
        {AGENTS.map((a) => <AgentCard key={a.key} agent={a} status={live.status?.[a.key]} />)}
      </div>

      {/* Row 3 — feed + incident panel */}
      <div className="mt-5 grid md:grid-cols-5 gap-4">
        <div className="md:col-span-3"><EventFeed events={live.events} /></div>
        <div className="md:col-span-2"><IncidentPanel incident={live.incident} events={live.events} report={live.report} /></div>
      </div>

      {/* Row 4 — health metrics */}
      <div className="mt-5"><HealthMetrics health={dash.health} /></div>

      {/* Row 5 — history */}
      <div className="mt-5"><IncidentHistory history={live.history} /></div>

      {/* Floating demo controls */}
      <div className="fixed bottom-6 right-6 flex gap-2">
        <button onClick={() => postAction("/clear")}
          className="bg-slate-700 hover:bg-slate-600 text-sm px-3 py-2 rounded-lg shadow-lg">Clear</button>
        <button onClick={() => postAction("/inject-anomaly")}
          className="bg-red-600 hover:bg-red-500 text-white font-semibold px-4 py-2 rounded-lg shadow-lg">
          Inject Anomaly 🔴
        </button>
      </div>
    </div>
  );
}
