"use client";
import { useEffect, useState } from "react";
import { getRateCardAnalysis, formatCurrency, formatPercent } from "@/lib/api";
import EmptyState from "@/components/EmptyState";
import { AlertTriangle } from "lucide-react";

function Skeleton({className = ""}: {className?: string}) {
  return <div className={`animate-pulse bg-white/10 rounded ${className}`} />;
}

export default function RateCardPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<"all" | "over" | "under">("all");

  useEffect(() => {
    getRateCardAnalysis()
      .then(setData)
      .catch((e: any) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const rows: any[] = Array.isArray(data) ? data : (data?.resources || data?.rows || []);
  const filtered = rows.filter(r => {
    if (filter === "all") return true;
    const dev = r.deviation_pct || 0;
    return filter === "over" ? dev > 0 : dev < 0;
  });

  const totalFutureImpact = rows.reduce((s: number, r: any) => s + (r.future_cost_impact || 0), 0);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Rate Card Deviation</h1>
        <p className="text-slate-400 text-sm mt-0.5">Actual LCR vs roster rate card — deviations over 10% flagged in red</p>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
          <AlertTriangle className="w-4 h-4" /> {error}
        </div>
      )}

      {!loading && rows.length > 0 && (
        <div className="grid grid-cols-3 gap-4">
          <div className="glass-card p-4">
            <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Resources Analyzed</p>
            <p className="text-2xl font-bold text-white">{rows.length}</p>
          </div>
          <div className="glass-card p-4">
            <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Over Rate</p>
            <p className="text-2xl font-bold text-red-400">{rows.filter(r => (r.deviation_pct || 0) > 10).length}</p>
          </div>
          <div className="glass-card p-4">
            <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Total Future Impact</p>
            <p className={`text-2xl font-bold ${totalFutureImpact > 0 ? "text-red-400" : "text-green-400"}`}>
              {formatCurrency(totalFutureImpact)}
            </p>
          </div>
        </div>
      )}

      <div className="flex gap-2">
        {(["all", "over", "under"] as const).map(f => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-colors ${filter === f ? "bg-indigo-600 text-white" : "bg-white/5 text-slate-400 hover:bg-white/10"}`}
          >
            {f === "all" ? "All" : f === "over" ? "Over Rate" : "Under Rate"}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="glass-card p-5 space-y-2">
          {Array.from({length: 8}).map((_, i) => <Skeleton key={i} className="h-10" />)}
        </div>
      ) : filtered.length === 0 ? (
        <EmptyState />
      ) : (
        <div className="glass-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-white/10">
                  <th className="text-left py-3 px-4 text-xs text-slate-500 font-semibold uppercase tracking-wider">Resource</th>
                  <th className="text-right py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Actual LCR</th>
                  <th className="text-right py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Roster LCR</th>
                  <th className="text-right py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Dev ($)</th>
                  <th className="text-right py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Dev %</th>
                  <th className="text-right py-3 px-4 text-xs text-slate-500 font-semibold uppercase tracking-wider">Future Impact</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((r: any, i: number) => {
                  const devPct = r.deviation_pct || 0;
                  const isOverThreshold = Math.abs(devPct) > 10;
                  return (
                    <tr key={i} className={`border-b border-white/5 hover:bg-white/5 ${isOverThreshold ? "border-l-2 border-l-red-500/50" : ""}`}>
                      <td className="py-2.5 px-4">
                        <p className="text-white font-medium">{r.name}</p>
                        <p className="text-xs text-slate-500">{r.enterprise_id} · {r.role} · {r.level}</p>
                      </td>
                      <td className="py-2.5 px-3 text-right text-slate-300">${(r.actual_lcr || 0).toFixed(0)}/hr</td>
                      <td className="py-2.5 px-3 text-right text-slate-400">${(r.roster_lcr || 0).toFixed(0)}/hr</td>
                      <td className={`py-2.5 px-3 text-right text-xs font-medium ${devPct > 0 ? "text-red-400" : "text-green-400"}`}>
                        {devPct > 0 ? "+" : ""}{formatCurrency(r.deviation_dollars || 0)}
                      </td>
                      <td className={`py-2.5 px-3 text-right text-xs font-bold ${isOverThreshold ? (devPct > 0 ? "text-red-400" : "text-green-400") : "text-slate-400"}`}>
                        {devPct > 0 ? "+" : ""}{formatPercent(devPct)}
                      </td>
                      <td className={`py-2.5 px-4 text-right font-medium ${(r.future_cost_impact || 0) > 0 ? "text-red-400" : "text-green-400"}`}>
                        {r.future_cost_impact ? formatCurrency(r.future_cost_impact) : "—"}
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
