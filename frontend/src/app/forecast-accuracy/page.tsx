"use client";
import { useEffect, useState } from "react";
import { getForecastAccuracy, formatPercent } from "@/lib/api";
import EmptyState from "@/components/EmptyState";
import { AlertTriangle } from "lucide-react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, ReferenceLine } from "recharts";

function Skeleton({className = ""}: {className?: string}) {
  return <div className={`animate-pulse bg-white/10 rounded ${className}`} />;
}

export default function ForecastAccuracyPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getForecastAccuracy()
      .then(setData)
      .catch((e: any) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const rows: any[] = Array.isArray(data) ? data : (data?.rows || data?.accuracy || []);
  const chartData = rows.map(r => ({
    name: r.name || r.ru_id,
    mape: +(r.mape || 0).toFixed(1),
    mae: +(r.mae || 0).toFixed(0),
  }));

  const avgMape = rows.length > 0 ? rows.reduce((s, r) => s + (r.mape || 0), 0) / rows.length : 0;

  const accuracyClass = (mape: number) =>
    mape < 5 ? "text-green-400 bg-green-500/20" :
    mape < 15 ? "text-amber-400 bg-amber-500/20" :
    "text-red-400 bg-red-500/20";

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Forecast Accuracy</h1>
        <p className="text-slate-400 text-sm mt-0.5">MAPE and MAE analysis — lower is better</p>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
          <AlertTriangle className="w-4 h-4" /> {error}
        </div>
      )}

      {!loading && rows.length > 0 && (
        <div className="grid grid-cols-3 gap-4">
          <div className="glass-card p-4">
            <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Avg MAPE</p>
            <p className={`text-2xl font-bold ${avgMape < 5 ? "text-green-400" : avgMape < 15 ? "text-amber-400" : "text-red-400"}`}>
              {formatPercent(avgMape)}
            </p>
          </div>
          <div className="glass-card p-4">
            <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Best MAPE</p>
            <p className="text-2xl font-bold text-green-400">{formatPercent(Math.min(...rows.map(r => r.mape || 0)))}</p>
          </div>
          <div className="glass-card p-4">
            <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Worst MAPE</p>
            <p className="text-2xl font-bold text-red-400">{formatPercent(Math.max(...rows.map(r => r.mape || 0)))}</p>
          </div>
        </div>
      )}

      {loading ? (
        <Skeleton className="h-64" />
      ) : rows.length === 0 ? (
        <EmptyState />
      ) : (
        <>
          <div className="glass-card p-5">
            <h2 className="text-sm font-semibold text-white mb-4">MAPE by RU (%)</h2>
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={chartData} margin={{left: 0}}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                <XAxis dataKey="name" tick={{fill: "#94a3b8", fontSize: 11}} axisLine={false} tickLine={false} />
                <YAxis tick={{fill: "#94a3b8", fontSize: 11}} axisLine={false} tickLine={false} unit="%" />
                <Tooltip
                  contentStyle={{background: "#1e293b", border: "1px solid rgba(255,255,255,0.1)", borderRadius: "8px"}}
                  formatter={(v: any) => [`${v}%`, "MAPE"]}
                />
                <ReferenceLine y={5} stroke="#22c55e" strokeDasharray="4 4" label={{value: "5% target", fill: "#22c55e", fontSize: 10}} />
                <ReferenceLine y={15} stroke="#ef4444" strokeDasharray="4 4" label={{value: "15% warn", fill: "#ef4444", fontSize: 10}} />
                <Bar dataKey="mape" fill="#6366f1" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="glass-card overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-white/10">
                    <th className="text-left py-3 px-4 text-xs text-slate-500 font-semibold uppercase tracking-wider">RU</th>
                    <th className="text-right py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">MAPE</th>
                    <th className="text-right py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">MAE ($K)</th>
                    <th className="text-right py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Months</th>
                    <th className="text-left py-3 px-4 text-xs text-slate-500 font-semibold uppercase tracking-wider">Accuracy</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.sort((a, b) => (b.mape || 0) - (a.mape || 0)).map((r: any) => (
                    <tr key={r.ru_id} className="border-b border-white/5 hover:bg-white/5">
                      <td className="py-2.5 px-4 text-white font-medium">{r.name || r.ru_id}</td>
                      <td className="py-2.5 px-3 text-right">
                        <span className={`text-xs px-2 py-0.5 rounded-full font-semibold ${accuracyClass(r.mape || 0)}`}>
                          {formatPercent(r.mape || 0)}
                        </span>
                      </td>
                      <td className="py-2.5 px-3 text-right text-slate-400">${((r.mae || 0) / 1000).toFixed(1)}K</td>
                      <td className="py-2.5 px-3 text-right text-slate-500">{r.months_compared || r.n || "—"}</td>
                      <td className="py-2.5 px-4">
                        <div className="w-24 h-1.5 bg-white/10 rounded-full overflow-hidden">
                          <div
                            className={`h-full rounded-full ${(r.mape || 0) < 5 ? "bg-green-500" : (r.mape || 0) < 15 ? "bg-amber-500" : "bg-red-500"}`}
                            style={{width: `${Math.max(0, 100 - Math.min(100, r.mape || 0))}%`}}
                          />
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
