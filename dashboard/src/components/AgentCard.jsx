import React from "react";

// The 6 agents in chain order. Keys match backend AGENT_KEYS.
export const AGENTS = [
  { key: "watchdog", name: "Watchdog", role: "Detects anomalies", emoji: "🐕" },
  { key: "investigator", name: "Investigator", role: "Finds root cause", emoji: "🔎" },
  { key: "financial", name: "Financial Impact", role: "Calculates loss", emoji: "💰" },
  { key: "fixer", name: "Fixer", role: "Sends real PO", emoji: "🔧" },
  { key: "comms", name: "Comms", role: "Emails customers", emoji: "✉️" },
  { key: "reporter", name: "Reporter", role: "Compiles report", emoji: "📋" },
];

const STYLES = {
  idle: { ring: "ring-slate-700", bg: "bg-slate-800/60", dot: "bg-slate-500", label: "IDLE", text: "text-slate-400" },
  working: { ring: "ring-amber-400", bg: "bg-amber-500/10", dot: "bg-amber-400 working-glow", label: "ACTIVE", text: "text-amber-300" },
  done: { ring: "ring-emerald-400", bg: "bg-emerald-500/10", dot: "bg-emerald-400", label: "DONE", text: "text-emerald-300" },
  error: { ring: "ring-red-500", bg: "bg-red-500/10", dot: "bg-red-500", label: "ERROR", text: "text-red-300" },
};

export default function AgentCard({ agent, status }) {
  const s = STYLES[status] || STYLES.idle;
  return (
    <div className={`rounded-xl ring-2 ${s.ring} ${s.bg} p-4 transition-all duration-300`}>
      <div className="flex items-center justify-between">
        <span className="text-2xl">{agent.emoji}</span>
        <span className={`h-3 w-3 rounded-full ${s.dot}`} />
      </div>
      <div className="mt-3 font-semibold text-slate-100 text-sm">{agent.name}</div>
      <div className="text-xs text-slate-400">{agent.role}</div>
      <div className={`mt-2 text-[11px] font-mono tracking-wider ${s.text}`}>{s.label}</div>
    </div>
  );
}
