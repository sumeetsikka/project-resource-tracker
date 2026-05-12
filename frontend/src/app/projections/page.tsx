"use client";
import { useEffect, useState } from "react";
import { getContractCountdown, formatCurrency, formatPercent } from "@/lib/api";
import EmptyState from "@/components/EmptyState";
import { AlertTriangle, Calendar } from "lucide-react";
import { ComposedChart, Line, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, ReferenceLine, Legend } from "recharts";

function Skeleton({className = ""}: {className?: string}) {
  return <div className={`animate-pulse bg-white/10 rounded ${className}`} />;
}

export default function ProjectionsPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getContractCountdown()
      .then(setData)
      .catch((e: any) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  // Backend returns parallel arrays; zip them into an object array for the chart/table.
  const projection: any[] = (() => {
    if (Array.isArray(data?.projection)) return data.projection;
    if (!data?.months) return [];
    const months: string[] = data.months;
    const ca: number[] = data.cumulative_actuals || [];
    const cf: number[] = data.cumulative_forecast || [];
    const bl: number[] = data.budget_line || [];
    const a: number[] = data.actuals || [];
    const f: number[] = data.forecast || [];
    const elapsed: number = data.months_elapsed ?? 0;
    return months.map((m, i) => ({
      month: m,
      cumulative_actuals: ca[i],
      cumulative_forecast: cf[i],
      budget_line: bl[i],
      actuals: a[i],
      forecast: f[i],
      is_forecast: i >= elapsed,
    }));
  })();
  const countdown = data?.countdown || {};
  const monthsRemaining: number = countdown.months_remaining ?? data?.months_remaining ?? 0;
  const pctElapsed: number = countdown.pct_elapsed ?? data?.pct_elapsed ?? 0;
  const contractEnd: string = countdown.contract_end ?? data?.contract_end ?? (data?.months?.[data.months.length - 1] ?? "");
  const budgetAtCompletion: number = data?.budget_at_completion ?? data?.total_budget ?? 0;
  const currentEAC: number = data?.current_eac ?? data?.total_eac ?? 0;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Projections</h1>
        <p className="text-slate-400 text-sm mt-0.5">Cumulative actuals + forecast vs budget line to contract end</p>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
          <AlertTriangle className="w-4 h-4" /> {error}
        </div>
      )}

      {/* Contract Countdown */}
      {!loading && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          <div className="glass-card p-4 sm:col-span-2">
            <p className="text-xs text-slate-400 uppercase tracking-wider mb-2">Contract Timeline</p>
            <div className="flex items-center gap-3 mb-2">
              <Calendar className="w-5 h-5 text-indigo-400 flex-shrink-0" />
              <div>
                <p className="text-lg font-bold text-white">{monthsRemaining} months remaining</p>
                <p className="text-xs text-slate-500">{contractEnd ? `Ends ${contractEnd}` : "End date TBD"}</p>
              </div>
            </div>
            <div className="w-full h-2.5 bg-white/10 rounded-full overflow-hidden">
              <div
                className="h-full rounded-full bg-indigo-500 transition-all"
                style={{width: `${Math.min(100, pctElapsed)}%`}}
              />
            </div>
            <div className="flex justify-between mt-1 text-xs text-slate-500">
              <span>Start</span>
              <span>{formatPercent(pctElapsed)} elapsed</span>
              <span>End</span>
            </div>
          </div>
          <div className="glass-card p-4">
            <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Budget at Completion</p>
            <p className="text-xl font-bold text-white">{formatCurrency(budgetAtCompletion)}</p>
          </div>
          <div className="glass-card p-4">
            <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Current EAC</p>
            <p className={`text-xl font-bold ${currentEAC > budgetAtCompletion ? "text-red-400" : "text-green-400"}`}>
              {formatCurrency(currentEAC)}
            </p>
          </div>
        </div>
      )}

      {loading ? (
        <Skeleton className="h-80" />
      ) : projection.length === 0 ? (
        <EmptyState />
      ) : (
        <div className="glass-card p-5">
          <h2 className="text-sm font-semibold text-white mb-4">Cumulative Spend vs Budget</h2>
          <ResponsiveContainer width="100%" height={340}>
            <ComposedChart data={projection}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="month" tick={{fill: "#94a3b8", fontSize: 11}} axisLine={false} tickLine={false} />
              <YAxis
                tick={{fill: "#94a3b8", fontSize: 11}}
                axisLine={false}
                tickLine={false}
                tickFormatter={v => `$${(v / 1_000_000).toFixed(1)}M`}
              />
              <Tooltip
                contentStyle={{background: "#1e293b", border: "1px solid rgba(255,255,255,0.1)", borderRadius: "8px"}}
                formatter={(v: any, name: string) => [`$${(v / 1000).toFixed(0)}K`, name]}
              />
              <Legend formatter={v => <span style={{color: "#94a3b8", fontSize: "11px"}}>{v}</span>} />
              {/* Budget line */}
              <Line type="monotone" dataKey="budget_line" stroke="#ef4444" strokeWidth={2} strokeDasharray="8 4" dot={false} name="Budget" />
              {/* Actuals area */}
              <Area type="monotone" dataKey="cumulative_actuals" stroke="#6366f1" fill="rgba(99,102,241,0.15)" strokeWidth={2} dot={false} name="Actuals" />
              {/* Forecast area */}
              <Area type="monotone" dataKey="cumulative_forecast" stroke="#22c55e" fill="rgba(34,197,94,0.1)" strokeWidth={2} strokeDasharray="4 2" dot={false} name="Forecast" />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Monthly detail table */}
      {!loading && projection.length > 0 && (
        <div className="glass-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-white/10">
                  <th className="text-left py-3 px-4 text-xs text-slate-500 font-semibold uppercase tracking-wider">Month</th>
                  <th className="text-right py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Actuals</th>
                  <th className="text-right py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Forecast</th>
                  <th className="text-right py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Cum. Actuals</th>
                  <th className="text-right py-3 px-4 text-xs text-slate-500 font-semibold uppercase tracking-wider">Budget Line</th>
                </tr>
              </thead>
              <tbody>
                {projection.map((p: any, i: number) => (
                  <tr key={i} className={`border-b border-white/5 hover:bg-white/5 ${p.is_forecast ? "opacity-70" : ""}`}>
                    <td className="py-2.5 px-4">
                      <div className="flex items-center gap-2">
                        <span className={`w-1.5 h-1.5 rounded-full ${p.is_forecast ? "bg-green-400" : "bg-indigo-400"}`} />
                        <span className="text-slate-300">{p.month}</span>
                        {p.is_forecast && <span className="text-xs text-slate-600">forecast</span>}
                      </div>
                    </td>
                    <td className="py-2.5 px-3 text-right text-slate-400">{p.actuals != null ? formatCurrency(p.actuals) : "—"}</td>
                    <td className="py-2.5 px-3 text-right text-green-400/70">{p.forecast != null ? formatCurrency(p.forecast) : "—"}</td>
                    <td className="py-2.5 px-3 text-right text-indigo-400">{p.cumulative_actuals != null ? formatCurrency(p.cumulative_actuals) : "—"}</td>
                    <td className="py-2.5 px-4 text-right text-red-400/70">{p.budget_line != null ? formatCurrency(p.budget_line) : "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
