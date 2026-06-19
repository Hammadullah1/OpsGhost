import React from "react";

// Progress stepper shown at the top of the onboarding page.
const STEPS = ["Business Info", "Connect Data", "What to Monitor"];

export default function OnboardingSteps({ current }) {
  return (
    <div className="flex items-center justify-center gap-2 mb-8">
      {STEPS.map((label, i) => {
        const n = i + 1;
        const active = n === current;
        const done = n < current;
        return (
          <React.Fragment key={label}>
            <div className="flex items-center gap-2">
              <span className={`h-8 w-8 rounded-full flex items-center justify-center text-sm font-semibold
                ${done ? "bg-emerald-500 text-white" : active ? "bg-cyan-500 text-slate-900" : "bg-slate-700 text-slate-400"}`}>
                {done ? "✓" : n}
              </span>
              <span className={`text-sm ${active ? "text-slate-100 font-medium" : "text-slate-500"}`}>{label}</span>
            </div>
            {n < STEPS.length && <div className="w-8 h-px bg-slate-700" />}
          </React.Fragment>
        );
      })}
    </div>
  );
}
