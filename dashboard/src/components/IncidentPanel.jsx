import React from "react";
import { Link } from "react-router-dom";

// Right-column current-incident card. Shows a live checklist driven by event + report state.
export default function IncidentPanel({ incident, events, report }) {
  if (!incident) {
    return (
      <div className="rounded-xl bg-slate-900/60 ring-1 ring-slate-800 p-6 text-center text-slate-500">
        <div className="text-4xl mb-2">👻</div>
        No active incidents. OpsGhost is watching.
      </div>
    );
  }

  const has = (substr) => events.some((e) => e.message.toLowerCase().includes(substr));
  const checklist = [
    { label: "Root cause identified", done: has("root") || has("analyzed orders") },
    { label: "Financial impact calculated", done: has("calculated impact") },
    { label: "Supplier PO sent", done: has("sent po") },
    { label: "Customer emails sent", done: has("apology") },
    { label: "Inventory restored", done: has("stock set") || has("stock to") },
  ];
  const resolved = report?.status === "resolved" || incident.resolved;

  return (
    <div className={`rounded-xl p-5 ring-2 ${resolved ? "ring-emerald-500 bg-emerald-500/5" : "ring-red-500 bg-red-500/5"}`}>
      <div className="flex items-center justify-between">
        <span className="font-mono text-xs text-slate-400">{incident.id}</span>
        <span className={`text-xs font-mono px-2 py-1 rounded ${resolved ? "bg-emerald-600" : "bg-red-600"} text-white`}>
          {incident.severity || "CRITICAL"}
        </span>
      </div>
      <div className="mt-2 text-sm text-slate-300">
        Detected {incident.detected_at ? new Date(incident.detected_at).toLocaleTimeString() : ""}
      </div>
      <ul className="mt-4 space-y-2 text-sm">
        {checklist.map((c) => (
          <li key={c.label} className={c.done ? "text-emerald-300" : "text-slate-400"}>
            {c.done ? "☑" : "⏳"} {c.label}
          </li>
        ))}
      </ul>
      {report && (
        <Link to={`/report/${report.id}`}
          className="mt-4 inline-block bg-cyan-500 hover:bg-cyan-400 text-slate-900 font-semibold px-4 py-2 rounded-lg text-sm">
          VIEW FULL REPORT →
        </Link>
      )}
    </div>
  );
}
