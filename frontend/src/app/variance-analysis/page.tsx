"use client";
import { useEffect, useState } from "react";
import { getVarianceTrend, getRUList, formatCurrency, formatPercent, RUSummary } from "@/lib/api";
import EmptyState from "@/components/EmptyState";
import { AlertTriangle } from "lucide-react";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, ReferenceLine, Legend } from "recharts";

const COLORS = ["#6366f1", "#22c55e", "#f59e0b", "#ef4444", "#06b6d4", "#8b5cf6"];

function Skeleton({className = ""}: {className?: string}) {
  return <div className={`animate-pulse bg-white/10 rounded ${className}`} />;
}

export default function VarianceAnalysisPage() {
  const [trendData, setTrendData] = useState<any>(null);
  const [rus, setRus] = useState<RUSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([getVarianceTrend(), getRUList().catch(() => ({rus: []}))])
      .then(([t, r]) => { setTrendData(t); setRus(r.rus || []); })
      .catch((e: any) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  // Build chart data: [{month, RU1: variance, RU2: variance, ...}]
  const ruIds: string[] = trendData?.ru_ids || [];
  const months: string[] = trendData?.months || [];
  const chartData = months.map(m => {
    const row: any = {month: m};
    ruIds.forEach((ruId: string) => {
      const series = trendData?.series?.[ruId];
      const point = series?.find((p: any) => p.month === m);
      row[ruId] = point?.variance || 0;
    });
    return row;
  });

  const tableRows: any[] = trendData?.table || trendData?.rows || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Variance Analysis</h1>
        <p className="text-slate-400 text-sm mt-0.5">Variance trend over time — Budget minus EAC</p>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
          <AlertTriangle className="w-4 h-4" /> {error}
        </div>
      )}

      {loading ? (
        <Skeleton className="h-72" />
      ) : chartData.length === 0 ? (
        <EmptyState />
      ) : (
        <div className="glass-card p-5">
          <h2 className="text-sm font-semibold text-white mb-4">Variance Trend by RU</h2>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="month" tick={{fill: "#94a3b8", fontSize: 11}} axisLine={false} tickLine={false} />
              <YAxis
                tick={{fill: "#94a3b8", fontSize: 11}}
                axisLine={false}
                tickLine={false}
                tickFormatter={v => `$${(v / 1000).toFixed(0)}K`}
              />
              <Tooltip
                contentStyle={{background: "#1e293b", border: "1px solid rgba(255,255,255,0.1)", borderRadius: "8px"}}
                formatter={(v: any, name: string) => [`$${(v / 1000).toFixed(1)}K`, name]}
              />
              <Legend formatter={v => <span style={{color: "#94a3b8", fontSize: "11px"}}>{v}</span>} />
              <ReferenceLine y={0} stroke="rgba(255,255,255,0.2)" strokeDasharray="4 4" />
              {ruIds.map((ruId: string, i: number) => (
                <Line
                  key={ruId}
                  type="monotone"
                  dataKey={ruId}
                  stroke={COLORS[i % COLORS.length]}
                  strokeWidth={2}
                  dot={false}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      {!loading && tableRows.length > 0 && (
        <div className="glass-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-white/10">
                  <th className="text-left py-3 px-4 text-xs text-slate-500 font-semibold uppercase tracking-wider">Month</th>
                  <th className="text-left py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">RU</th>
                  <th className="text-right py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Baseline</th>
                  <th className="text-right py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Actuals</th>
                  <th className="text-right py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Variance</th>
                  <th className="text-right py-3 px-4 text-xs text-slate-500 font-semibold uppercase tracking-wider">Var %</th>
                </tr>
              </thead>
              <tbody>
                {tableRows.slice(0, 50).map((r: any, i: number) => {
                  const varPct = r.variance_pct || (r.baseline > 0 ? (r.variance / r.baseline) * 100 : 0);
                  return (
                    <tr key={i} className="border-b border-white/5 hover:bg-white/5">
                      <td className="py-2.5 px-4 text-slate-400">{r.month}</td>
                      <td className="py-2.5 px-3 text-white font-medium">{r.ru_id || r.name}</td>
                      <td className="py-2.5 px-3 text-right text-slate-400">{formatCurrency(r.baseline || 0)}</td>
                      <td className="py-2.5 px-3 text-right text-slate-300">{formatCurrency(r.actuals || 0)}</td>
                      <td className={`py-2.5 px-3 text-right font-medium ${r.variance >= 0 ? "text-green-400" : "text-red-400"}`}>
                        {r.variance >= 0 ? "+" : ""}{formatCurrency(r.variance || 0)}
                      </td>
                      <td className={`py-2.5 px-4 text-right text-xs ${varPct >= 0 ? "text-green-400" : "text-red-400"}`}>
                        {varPct >= 0 ? "+" : ""}{formatPercent(varPct)}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
