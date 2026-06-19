import React from "react";
import { Link } from "react-router-dom";
import { useStats } from "../hooks/useDashboard";

// Screen 1 — Landing. One job: make them click "Get Started".
export default function Landing() {
  const stats = useStats();

  return (
    <div className="min-h-screen text-slate-100">
      {/* Header */}
      <header className="flex items-center justify-between px-6 py-5 max-w-6xl mx-auto">
        <div className="flex items-center gap-2 font-bold text-2xl">
          <span>👻</span> Ops<span className="text-cyan-400">Ghost</span>
        </div>
        <Link to="/onboarding" className="bg-emerald-500 hover:bg-emerald-400 text-slate-900 font-semibold px-5 py-2 rounded-lg">
          Get Started
        </Link>
      </header>

      {/* Hero */}
      <section className="text-center px-6 pt-16 pb-12 max-w-3xl mx-auto">
        <h1 className="text-5xl font-bold leading-tight">Your business runs at 2AM. So do we.</h1>
        <p className="mt-5 text-lg text-slate-400">
          OpsGhost monitors your business 24/7 and fixes problems before you wake up.
          Zero setup. Zero technical knowledge required.
        </p>
        <Link to="/onboarding" className="mt-8 inline-block bg-emerald-500 hover:bg-emerald-400 text-slate-900 font-bold text-lg px-8 py-4 rounded-xl">
          Connect Your Business — Free
        </Link>
        <p className="mt-3 text-sm text-slate-500">No credit card. No code. Just paste your Google Sheet.</p>
      </section>

      {/* Live stats bar */}
      <section className="max-w-4xl mx-auto px-6">
        <div className="grid grid-cols-3 gap-4 rounded-2xl bg-slate-900/70 ring-1 ring-slate-800 p-6 text-center">
          <div>
            <div className="text-3xl font-bold text-cyan-400">{stats.businesses_monitored}</div>
            <div className="text-sm text-slate-400">businesses monitored</div>
          </div>
          <div>
            <div className="text-3xl font-bold text-emerald-400">Rs.{Number(stats.protected_this_week).toLocaleString()}</div>
            <div className="text-sm text-slate-400">protected this week</div>
          </div>
          <div>
            <div className="text-3xl font-bold text-violet-400">{stats.incidents_resolved}</div>
            <div className="text-sm text-slate-400">incidents resolved automatically</div>
          </div>
        </div>
      </section>

      {/* How it works */}
      <section className="max-w-4xl mx-auto px-6 py-16">
        <div className="grid md:grid-cols-3 gap-6">
          {[
            { icon: "📋", title: "Paste your Google Sheet link" },
            { icon: "👁️", title: "OpsGhost watches everything" },
            { icon: "✅", title: "Wake up to solved problems" },
          ].map((s, i) => (
            <div key={i} className="rounded-xl bg-slate-900/60 ring-1 ring-slate-800 p-6 text-center">
              <div className="text-4xl mb-3">{s.icon}</div>
              <div className="font-semibold">Step {i + 1}</div>
              <div className="text-slate-400 text-sm mt-1">{s.title}</div>
            </div>
          ))}
        </div>
      </section>

      {/* Demo preview */}
      <section className="max-w-4xl mx-auto px-6 pb-16 text-center">
        <div className="rounded-2xl bg-slate-900/70 ring-1 ring-slate-800 p-10">
          <div className="text-slate-400 mb-4">This is what happens while you sleep.</div>
          <div className="flex justify-center gap-3 flex-wrap">
            {["🐕", "🔎", "💰", "🔧", "✉️", "📋"].map((e, i) => (
              <span key={i} className="text-3xl working-glow" style={{ animationDelay: `${i * 0.2}s` }}>{e}</span>
            ))}
          </div>
          <Link to="/dashboard" className="mt-6 inline-block text-cyan-400 hover:text-cyan-300 text-sm">
            See the live dashboard →
          </Link>
        </div>
      </section>

      <footer className="text-center text-slate-600 text-sm py-8">
        Built at Band Hackathon 2026 by Team Los Santos Coders
      </footer>
    </div>
  );
}
