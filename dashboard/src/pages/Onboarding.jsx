import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import OnboardingSteps from "../components/OnboardingSteps";

const SERVICE_ACCOUNT = "opsghost-bot@opsghost.iam.gserviceaccount.com";

export default function Onboarding() {
  const nav = useNavigate();
  const [step, setStep] = useState(1);
  const [form, setForm] = useState({
    name: "", owner_name: "", whatsapp: "+92", email: "", business_type: "Online Store",
    sheet_url: "", monitors: ["stock", "orders", "tickets", "cashflow"],
    alert_channels: ["whatsapp", "email"], scan_seconds: 60,
  });
  const [sheetState, setSheetState] = useState(null); // {ok, message} | {ok:false, error}
  const [sharedChecked, setSharedChecked] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const set = (k, v) => setForm((f) => ({ ...f, [k]: v }));
  const toggle = (key, val) => set(key, form[key].includes(val) ? form[key].filter((x) => x !== val) : [...form[key], val]);

  const validateSheet = async () => {
    setSheetState({ loading: true });
    try {
      const res = await fetch(`/validate-sheet?url=${encodeURIComponent(form.sheet_url)}`);
      setSheetState(await res.json());
    } catch {
      setSheetState({ ok: false, error: "Network error validating sheet." });
    }
  };

  const submit = async () => {
    setSubmitting(true);
    try {
      const res = await fetch("/onboard", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(form),
      });
      const json = await res.json();
      nav(json.business_id ? `/dashboard/${json.business_id}` : "/dashboard");
    } catch {
      setSubmitting(false);
    }
  };

  const input = "w-full bg-slate-800 ring-1 ring-slate-700 rounded-lg px-3 py-2 text-slate-100 focus:ring-cyan-400 outline-none";
  const label = "block text-sm text-slate-400 mb-1 mt-3";

  return (
    <div className="min-h-screen text-slate-100 px-6 py-10 max-w-2xl mx-auto">
      <div className="flex items-center gap-2 font-bold text-xl mb-8">👻 Ops<span className="text-cyan-400">Ghost</span></div>
      <OnboardingSteps current={step} />

      <div className="rounded-2xl bg-slate-900/70 ring-1 ring-slate-800 p-6">
        {step === 1 && (
          <div>
            <h2 className="text-xl font-semibold mb-1">Tell us about your business</h2>
            <label className={label}>Business Name</label>
            <input className={input} value={form.name} onChange={(e) => set("name", e.target.value)} placeholder="Ahmed's Electronics" />
            <label className={label}>Your Name</label>
            <input className={input} value={form.owner_name} onChange={(e) => set("owner_name", e.target.value)} placeholder="Ahmed" />
            <label className={label}>WhatsApp Number</label>
            <input className={input} value={form.whatsapp} onChange={(e) => set("whatsapp", e.target.value)} placeholder="+92 300 1234567" />
            <label className={label}>Email Address</label>
            <input className={input} value={form.email} onChange={(e) => set("email", e.target.value)} placeholder="you@business.com" />
            <label className={label}>Business Type</label>
            <select className={input} value={form.business_type} onChange={(e) => set("business_type", e.target.value)}>
              <option>Online Store</option><option>Restaurant</option><option>Retail Shop</option><option>Other</option>
            </select>
            <button disabled={!form.name || !form.email} onClick={() => setStep(2)}
              className="mt-6 w-full bg-cyan-500 hover:bg-cyan-400 disabled:opacity-40 text-slate-900 font-semibold py-3 rounded-lg">
              Continue →
            </button>
          </div>
        )}

        {step === 2 && (
          <div>
            <h2 className="text-xl font-semibold mb-1">Connect your Google Sheet</h2>
            <p className="text-sm text-slate-400">Your Sheet must have these columns:</p>
            <div className="mt-3 overflow-x-auto">
              <table className="text-xs w-full ring-1 ring-slate-700 rounded">
                <thead><tr className="bg-slate-800 text-slate-300">
                  {["Product", "Stock", "Threshold", "Supplier Email", "Status"].map((h) => <th key={h} className="px-2 py-1 text-left">{h}</th>)}
                </tr></thead>
                <tbody><tr className="text-slate-500">
                  <td className="px-2 py-1">Wireless Headphones</td><td className="px-2 py-1">50</td><td className="px-2 py-1">10</td><td className="px-2 py-1">supplier@x.com</td><td className="px-2 py-1">OK</td>
                </tr></tbody>
              </table>
            </div>
            <a className="text-cyan-400 text-sm mt-3 inline-block" href="https://docs.google.com/spreadsheets" target="_blank" rel="noreferrer">
              Click here to copy our template Sheet
            </a>
            <label className={label}>Paste your Google Sheet link here</label>
            <input className={input} value={form.sheet_url} onChange={(e) => set("sheet_url", e.target.value)} placeholder="https://docs.google.com/spreadsheets/d/..." />
            <p className="text-xs text-slate-500 mt-2">Share your Sheet with this email address first:</p>
            <code className="block bg-slate-800 rounded px-3 py-2 text-xs text-emerald-300 mt-1 select-all">{SERVICE_ACCOUNT}</code>
            <label className="flex items-center gap-2 mt-3 text-sm text-slate-300">
              <input type="checkbox" checked={sharedChecked} onChange={(e) => setSharedChecked(e.target.checked)} />
              I've shared my Sheet with the email above
            </label>
            {sheetState?.ok && <div className="mt-3 text-emerald-400 text-sm">✓ {sheetState.message}</div>}
            {sheetState && sheetState.ok === false && <div className="mt-3 text-red-400 text-sm">✗ {sheetState.error}</div>}
            <div className="flex gap-3 mt-6">
              <button onClick={() => setStep(1)} className="px-4 py-3 rounded-lg bg-slate-700 hover:bg-slate-600">← Back</button>
              {!sheetState?.ok ? (
                <button disabled={!form.sheet_url || !sharedChecked} onClick={validateSheet}
                  className="flex-1 bg-cyan-500 hover:bg-cyan-400 disabled:opacity-40 text-slate-900 font-semibold py-3 rounded-lg">
                  Connect Sheet →
                </button>
              ) : (
                <button onClick={() => setStep(3)} className="flex-1 bg-emerald-500 hover:bg-emerald-400 text-slate-900 font-semibold py-3 rounded-lg">
                  Continue →
                </button>
              )}
            </div>
          </div>
        )}

        {step === 3 && (
          <div>
            <h2 className="text-xl font-semibold mb-3">Choose what to monitor</h2>
            {[
              ["stock", "Stock levels", "Alert me when products run out"],
              ["orders", "Order failures", "Alert me when checkout fails"],
              ["tickets", "Customer complaints", "Alert me when negative reviews spike"],
              ["cashflow", "Cash flow", "Alert me when balance gets risky"],
            ].map(([key, title, sub]) => (
              <label key={key} className="flex items-start justify-between gap-3 py-3 border-b border-slate-800">
                <div>
                  <div className="text-slate-200">{title}</div>
                  <div className="text-xs text-slate-500">{sub}</div>
                </div>
                <input type="checkbox" className="mt-1 h-5 w-5" checked={form.monitors.includes(key)} onChange={() => toggle("monitors", key)} />
              </label>
            ))}
            <label className={label}>Alert me via:</label>
            <div className="flex gap-4">
              {["whatsapp", "email"].map((c) => (
                <label key={c} className="flex items-center gap-2 text-sm text-slate-300 capitalize">
                  <input type="checkbox" checked={form.alert_channels.includes(c)} onChange={() => toggle("alert_channels", c)} /> {c}
                </label>
              ))}
            </div>
            <label className={label}>Scan frequency:</label>
            <select className={input} value={form.scan_seconds} onChange={(e) => set("scan_seconds", Number(e.target.value))}>
              <option value={60}>Every 60 seconds</option>
              <option value={120}>Every 2 minutes</option>
              <option value={300}>Every 5 minutes</option>
            </select>
            <div className="flex gap-3 mt-6">
              <button onClick={() => setStep(2)} className="px-4 py-3 rounded-lg bg-slate-700 hover:bg-slate-600">← Back</button>
              <button disabled={submitting} onClick={submit}
                className="flex-1 bg-emerald-500 hover:bg-emerald-400 disabled:opacity-40 text-slate-900 font-bold py-3 rounded-lg">
                {submitting ? "Starting…" : "Start Monitoring My Business"}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
