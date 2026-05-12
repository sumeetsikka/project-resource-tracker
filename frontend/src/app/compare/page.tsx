"use client";
import { useEffect, useState } from "react";
import { getRUList, getRUDetail, getRUMonthly, formatCurrency, formatPercent, RUSummary } from "@/lib/api";
import HealthBadge from "@/components/HealthBadge";
import EmptyState from "@/components/EmptyState";
import { AlertTriangle } from "lucide-react";
import { ComposedChart, Line, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Legend } from "recharts";

export default function ComparePage() {
  const [rus, setRus] = useState<RUSummary[]>([]);
  const [ruA, setRuA] = useState("");
  const [ruB, setRuB] = useState("");
  const [detailA, setDetailA] = useState<any>(null);
  const [detailB, setDetailB] = useState<any>(null);
  const [monthlyA, setMonthlyA] = useState<any>(null);
  const [monthlyB, setMonthlyB] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getRUList().then(r => setRus(r.rus || [])).catch(e => setError(e.message));
  }, []);

  const compare = async () => {
    if (!ruA || !ruB) { setError("Select two RUs"); return; }
    setLoading(true);
    setError(null);
    try {
      const [dA, dB, mA, mB] = await Promise.all([
        getRUDetail(ruA),
        getRUDetail(ruB),
        getRUMonthly(ruA).catch(() => null),
        getRUMonthly(ruB).catch(() => null),
      ]);
      setDetailA(dA);
      setDetailB(dB);
      setMonthlyA(mA);
      setMonthlyB(mB);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  // Build combined monthly chart data
  const chartData: any[] = [];
  if (monthlyA?.months && monthlyB?.months) {
    const allMonths = [...new Set([...(monthlyA.months || []), ...(monthlyB.months || [])])].sort();
    const aByMonth: Record<string, any> = {};
    const bByMonth: Record<string, any> = {};
    (monthlyA.data || []).forEach((d: any) => { aByMonth[d.month] = d; });
    (monthlyB.data || []).forEach((d: any) => { bByMonth[d.month] = d; });
    allMonths.forEach(m => {
      chartData.push({
        month: m,
        [`${ruA} Actuals`]: aByMonth[m]?.actuals || 0,
        [`${ruB} Actuals`]: bByMonth[m]?.actuals || 0,
      });
    });
  }

  const METRICS: {label: string; key: string; fmt: (v: any) => string}[] = [
    {label: "Total Budget", key: "total_budget", fmt: formatCurrency},
    {label: "Total Actuals", key: "total_actuals", fmt: formatCurrency},
    {label: "Total EAC", key: "total_eac", fmt: formatCurrency},
    {label: "Variance", key: "variance", fmt: formatCurrency},
    {label: "% Complete", key: "pct_complete", fmt: formatPercent},
    {label: "Headcount", key: "headcount", fmt: (v: number) => v.toString()},
    {label: "Phase", key: "phase", fmt: (v: string) => v},
    {label: "PM", key: "pm", fmt: (v: string) => v || "—"},
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">RU Compare</h1>
        <p className="text-slate-400 text-sm mt-0.5">Side-by-side comparison of two Reporting Units</p>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
          <AlertTriangle className="w-4 h-4" /> {error}
        </div>
      )}

      <div className="glass-card p-5 flex flex-wrap items-end gap-4">
        <div>
          <label className="text-xs text-slate-400 uppercase tracking-wider mb-1.5 block">RU A</label>
          <select value={ruA} onChange={e => setRuA(e.target.value)} className="bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white outline-none min-w-48">
            <option value="">— Select RU —</option>
            {rus.map(r => <option key={r.ru_id} value={r.ru_id}>{r.name || r.ru_id}</option>)}
          </select>
        </div>
        <div>
          <label className="text-xs text-slate-400 uppercase tracking-wider mb-1.5 block">RU B</label>
          <select value={ruB} onChange={e => setRuB(e.target.value)} className="bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white outline-none min-w-48">
            <option value="">— Select RU —</option>
            {rus.map(r => <option key={r.ru_id} value={r.ru_id}>{r.name || r.ru_id}</option>)}
          </select>
        </div>
        <button
          onClick={compare}
          disabled={loading || !ruA || !ruB}
          className="px-5 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-lg text-sm font-medium transition-colors"
        >
          {loading ? "Loading..." : "Compare"}
        </button>
      </div>

      {!detailA && !detailB ? (
        <EmptyState message="Select two RUs and click Compare" />
      ) : (
        <>
          {/* Comparison table */}
          <div className="glass-card overflow-hidden">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-white/10">
                  <th className="text-left py-3 px-4 text-xs text-slate-500 font-semibold w-1/3">Metric</th>
                  <th className="text-right py-3 px-4 text-xs text-indigo-400 font-semibold">{detailA?.name || ruA}</th>
                  <th className="text-right py-3 px-4 text-xs text-purple-400 font-semibold">{detailB?.name || ruB}</th>
                </tr>
              </thead>
              <tbody>
                <tr className="border-b border-white/10">
                  <td className="py-2.5 px-4 text-slate-400">Health</td>
                  <td className="py-2.5 px-4 text-right">
                    {detailA ? <HealthBadge status={detailA.status} score={detailA.health_score} /> : "—"}
                  </td>
                  <td className="py-2.5 px-4 text-right">
                    {detailB ? <HealthBadge status={detailB.status} score={detailB.health_score} /> : "—"}
                  </td>
                </tr>
                {METRICS.map(m => {
                  const vA = detailA?.[m.key];
                  const vB = detailB?.[m.key];
                  return (
                    <tr key={m.key} className="border-b border-white/5 hover:bg-white/5">
                      <td className="py-2.5 px-4 text-slate-400">{m.label}</td>
                      <td className={`py-2.5 px-4 text-right font-medium ${
                        m.key === "variance" ? ((vA ?? 0) >= 0 ? "text-green-400" : "text-red-400") : "text-white"
                      }`}>
                        {vA != null ? m.fmt(vA) : "—"}
                      </td>
                      <td className={`py-2.5 px-4 text-right font-medium ${
                        m.key === "variance" ? ((vB ?? 0) >= 0 ? "text-green-400" : "text-red-400") : "text-white"
                      }`}>
                        {vB != null ? m.fmt(vB) : "—"}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          {/* Monthly chart */}
          {chartData.length > 0 && (
            <div className="glass-card p-5">
              <h2 className="text-sm font-semibold text-white mb-4">Monthly Actuals Comparison</h2>
              <ResponsiveContainer width="100%" height={260}>
                <ComposedChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                  <XAxis dataKey="month" tick={{fill: "#94a3b8", fontSize: 11}} axisLine={false} tickLine={false} />
                  <YAxis tick={{fill: "#94a3b8", fontSize: 11}} axisLine={false} tickLine={false} tickFormatter={v => `$${(v/1000).toFixed(0)}K`} />
                  <Tooltip
                    contentStyle={{background: "#1e293b", border: "1px solid rgba(255,255,255,0.1)", borderRadius: "8px"}}
                    formatter={(v: any) => [`$${(v/1000).toFixed(1)}K`]}
                  />
                  <Legend />
                  <Line type="monotone" dataKey={`${ruA} Actuals`} stroke="#6366f1" strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey={`${ruB} Actuals`} stroke="#8b5cf6" strokeWidth={2} dot={false} />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          )}
        </>
      )}
    </div>
  );
}
