"use client";
import { useEffect, useState } from "react";
import { getResourcesByLevel, formatCurrency } from "@/lib/api";
import EmptyState from "@/components/EmptyState";
import { AlertTriangle } from "lucide-react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Cell } from "recharts";

const COLORS = ["#6366f1", "#22c55e", "#f59e0b", "#ef4444", "#06b6d4", "#8b5cf6", "#ec4899"];

export default function RoleGapsPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [view, setView] = useState<"count" | "cost">("count");

  useEffect(() => {
    getResourcesByLevel()
      .then(setData)
      .catch((e: any) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const rows: any[] = Array.isArray(data) ? data : (data?.levels || data?.rows || []);
  const chartData = rows.map((r: any, i: number) => ({
    name: r.level,
    value: view === "count" ? (r.count || 0) : Math.round((r.total_cost || 0) / 1000),
    color: COLORS[i % COLORS.length],
  }));

  const total = rows.reduce((s: number, r: any) => s + (r.count || 0), 0);
  const totalCost = rows.reduce((s: number, r: any) => s + (r.total_cost || 0), 0);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Workforce Mix</h1>
        <p className="text-slate-400 text-sm mt-0.5">Headcount and cost distribution by level</p>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
          <AlertTriangle className="w-4 h-4" /> {error}
        </div>
      )}

      <div className="flex gap-2">
        <button onClick={() => setView("count")} className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-colors ${view === "count" ? "bg-indigo-600 text-white" : "bg-white/5 text-slate-400 hover:bg-white/10"}`}>
          Headcount
        </button>
        <button onClick={() => setView("cost")} className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-colors ${view === "cost" ? "bg-indigo-600 text-white" : "bg-white/5 text-slate-400 hover:bg-white/10"}`}>
          Cost ($K)
        </button>
      </div>

      {loading ? (
        <div className="glass-card p-5 h-80 animate-pulse bg-white/5" />
      ) : rows.length === 0 ? (
        <EmptyState />
      ) : (
        <>
          <div className="glass-card p-5">
            <h2 className="text-sm font-semibold text-white mb-4">
              {view === "count" ? "Headcount by Level" : "Cost by Level ($K)"}
            </h2>
            <ResponsiveContainer width="100%" height={280}>
              <BarChart data={chartData} margin={{left: 0, right: 0}}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis dataKey="name" tick={{fill: "#94a3b8", fontSize: 12}} axisLine={false} tickLine={false} />
                <YAxis tick={{fill: "#94a3b8", fontSize: 12}} axisLine={false} tickLine={false} />
                <Tooltip
                  contentStyle={{background: "#1e293b", border: "1px solid rgba(255,255,255,0.1)", borderRadius: "8px"}}
                  labelStyle={{color: "#94a3b8"}}
                  formatter={(v: any) => [view === "cost" ? `$${v}K` : v, view === "count" ? "Headcount" : "Cost"]}
                />
                <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                  {chartData.map((entry, i) => (
                    <Cell key={i} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="glass-card overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-white/10">
                    <th className="text-left py-3 px-4 text-xs text-slate-500 font-semibold uppercase tracking-wider">Level</th>
                    <th className="text-right py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Count</th>
                    <th className="text-right py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">% of Total</th>
                    <th className="text-right py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Avg LCR/hr</th>
                    <th className="text-right py-3 px-4 text-xs text-slate-500 font-semibold uppercase tracking-wider">Total Cost</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((r: any, i: number) => (
                    <tr key={r.level} className="border-b border-white/5 hover:bg-white/5">
                      <td className="py-2.5 px-4">
                        <div className="flex items-center gap-2">
                          <span className="w-2.5 h-2.5 rounded-full flex-shrink-0" style={{background: COLORS[i % COLORS.length]}} />
                          <span className="text-white font-medium">{r.level}</span>
                        </div>
                      </td>
                      <td className="py-2.5 px-3 text-right text-slate-300">{r.count}</td>
                      <td className="py-2.5 px-3 text-right">
                        <div className="flex items-center justify-end gap-2">
                          <div className="w-16 h-1.5 bg-white/10 rounded-full overflow-hidden">
                            <div
                              className="h-full rounded-full"
                              style={{width: `${total > 0 ? (r.count / total) * 100 : 0}%`, background: COLORS[i % COLORS.length]}}
                            />
                          </div>
                          <span className="text-slate-400 text-xs w-10">{total > 0 ? ((r.count / total) * 100).toFixed(1) : 0}%</span>
                        </div>
                      </td>
                      <td className="py-2.5 px-3 text-right text-slate-400">${(r.avg_lcr || 0).toFixed(0)}</td>
                      <td className="py-2.5 px-4 text-right font-medium text-white">{formatCurrency(r.total_cost || 0)}</td>
                    </tr>
                  ))}
                  <tr className="border-t-2 border-white/20 bg-white/5 font-semibold">
                    <td className="py-3 px-4 text-white">TOTAL</td>
                    <td className="py-3 px-3 text-right text-white">{total}</td>
                    <td className="py-3 px-3 text-right text-slate-400">100%</td>
                    <td className="py-3 px-3 text-right text-slate-400">—</td>
                    <td className="py-3 px-4 text-right text-white">{formatCurrency(totalCost)}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
