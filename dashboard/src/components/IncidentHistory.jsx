import React from "react";

// Row 5: past incidents table. Driven by the log's `history` (seeded + grows on each resolve).
export default function IncidentHistory({ history }) {
  const rows = history || [];
  return (
    <div className="rounded-xl bg-slate-900/60 ring-1 ring-slate-800 p-4">
      <div className="text-sm text-slate-400 mb-3">Incident History</div>
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-slate-500 border-b border-slate-800">
            <th className="py-2 font-medium">Date</th>
            <th className="py-2 font-medium">Type</th>
            <th className="py-2 font-medium">Duration</th>
            <th className="py-2 font-medium">Financial Impact</th>
            <th className="py-2 font-medium">Status</th>
          </tr>
        </thead>
        <tbody>
          {rows.length === 0 && (
            <tr><td colSpan={5} className="py-3 text-slate-600">No incidents yet.</td></tr>
          )}
          {rows.map((r, i) => (
            <tr key={i} className="border-b border-slate-800/50 last:border-0">
              <td className="py-2 text-slate-300">{r.date}</td>
              <td className="py-2 text-slate-300">{r.type}</td>
              <td className="py-2 text-slate-300">{r.duration}</td>
              <td className="py-2 text-emerald-300">{r.impact}</td>
              <td className="py-2"><span className="text-emerald-400">{r.status} ✓</span></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
