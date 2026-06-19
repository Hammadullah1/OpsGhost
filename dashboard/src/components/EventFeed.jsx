import React, { useEffect, useRef } from "react";

const AGENT_COLOR = {
  watchdog: "text-sky-400",
  investigator: "text-violet-400",
  financial: "text-amber-400",
  fixer: "text-orange-400",
  comms: "text-pink-400",
  reporter: "text-emerald-400",
};
const LEVEL_COLOR = { info: "text-slate-300", alert: "text-amber-300", warn: "text-yellow-400", error: "text-red-400" };

export default function EventFeed({ events }) {
  const endRef = useRef(null);
  const wrapRef = useRef(null);
  const stick = useRef(true);

  // Auto-scroll to newest unless the user scrolled up.
  const onScroll = () => {
    const el = wrapRef.current;
    if (!el) return;
    stick.current = el.scrollHeight - el.scrollTop - el.clientHeight < 40;
  };
  useEffect(() => {
    const el = wrapRef.current;
    if (el && stick.current) {
      el.scrollTo({
        top: el.scrollHeight,
        behavior: "smooth",
      });
    }
  }, [events]);

  return (
    <div className="rounded-xl bg-slate-900/80 ring-1 ring-slate-800 p-4 h-[420px] flex flex-col">
      <div className="text-slate-500 mb-2 text-sm font-mono">live event feed</div>
      <div ref={wrapRef} onScroll={onScroll} className="flex-1 overflow-y-auto font-mono text-sm">
        {events.length === 0 && <div className="text-slate-600">Waiting for activity… click “Inject Anomaly”.</div>}
        {events.map((e, i) => (
          <div key={i} className="py-1 border-b border-slate-800/60 last:border-0">
            <span className="text-slate-600">{new Date(e.ts).toLocaleTimeString()}</span>{" "}
            <span className={AGENT_COLOR[e.agent] || "text-cyan-400"}>[{e.agent}]</span>{" "}
            <span className={LEVEL_COLOR[e.level] || "text-slate-300"}>{e.message}</span>
          </div>
        ))}
        <div ref={endRef} />
      </div>
    </div>
  );
}
