import React from "react";
import {
  PieChart, Pie, Cell, RadialBarChart, RadialBar, BarChart, Bar,
  LineChart, Line, ResponsiveContainer,
} from "recharts";

// Row 4: four live business-health cards. Reads the /dashboard `health` payload.
const card = "rounded-xl bg-slate-900/60 ring-1 ring-slate-800 p-4";

function colorFor(pct, goodAbove = 90, warnAbove = 70) {
  if (pct >= goodAbove) return "#34d399"; // emerald
  if (pct >= warnAbove) return "#fbbf24"; // amber
  return "#f87171"; // red
}

export default function HealthMetrics({ health }) {
  const h = health || {};
  const orderSuccess = h.order_success_pct ?? 0;
  const stock = h.stock_health_pct ?? 0;
  const balance = h.cash_balance ?? 0;
  const negative = h.negative_tickets ?? 0;

  // small synthetic 14-pt cashflow trend ending near current balance
  const trend = Array.from({ length: 14 }, (_, i) => ({
    d: i, v: Math.round(balance * (0.9 + (i / 14) * 0.1)),
  }));
  // sentiment gauge: fewer negative tickets = healthier
  const sentimentPct = Math.max(0, 100 - negative * 12);

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
      {/* Orders last 4h */}
      <div className={card}>
        <div className="text-xs text-slate-400">Orders (last 4h)</div>
        <div className="text-2xl font-bold" style={{ color: colorFor(orderSuccess) }}>{orderSuccess}%</div>
        <div className="h-10">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={[{ n: "ok", v: orderSuccess }, { n: "fail", v: 100 - orderSuccess }]}>
              <Bar dataKey="v" radius={3}>
                <Cell fill={colorFor(orderSuccess)} />
                <Cell fill="#334155" />
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="text-[11px] text-slate-500">success rate</div>
      </div>

      {/* Stock health donut */}
      <div className={card}>
        <div className="text-xs text-slate-400">Stock Health</div>
        <div className="h-20 relative">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie data={[{ v: stock }, { v: 100 - stock }]} dataKey="v" innerRadius={24} outerRadius={36} startAngle={90} endAngle={-270}>
                <Cell fill={colorFor(stock, 80, 50)} />
                <Cell fill="#1e293b" />
              </Pie>
            </PieChart>
          </ResponsiveContainer>
          <div className="absolute inset-0 flex items-center justify-center text-sm font-bold text-slate-200">{stock}%</div>
        </div>
        <div className="text-[11px] text-slate-500">above threshold</div>
      </div>

      {/* Cash flow sparkline */}
      <div className={card}>
        <div className="text-xs text-slate-400">Cash Flow</div>
        <div className="text-lg font-bold text-slate-200">Rs.{Number(balance).toLocaleString()}</div>
        <div className="h-10">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={trend}>
              <Line type="monotone" dataKey="v" stroke="#34d399" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
        <div className="text-[11px] text-slate-500">{h.cash_days_to_zero ?? "—"}d runway</div>
      </div>

      {/* Customer sentiment gauge */}
      <div className={card}>
        <div className="text-xs text-slate-400">Customer Sentiment</div>
        <div className="h-20 relative">
          <ResponsiveContainer width="100%" height="100%">
            <RadialBarChart innerRadius="70%" outerRadius="100%" data={[{ v: sentimentPct, fill: colorFor(sentimentPct) }]} startAngle={180} endAngle={0}>
              <RadialBar background dataKey="v" cornerRadius={6} />
            </RadialBarChart>
          </ResponsiveContainer>
          <div className="absolute inset-0 flex items-end justify-center pb-1 text-sm font-bold text-slate-200">{negative} neg</div>
        </div>
        <div className="text-[11px] text-slate-500">tickets (3h)</div>
      </div>
    </div>
  );
}
