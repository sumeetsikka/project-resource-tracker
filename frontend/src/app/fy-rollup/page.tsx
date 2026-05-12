"use client";
import { useEffect, useState } from "react";
import { getFYRollup, formatCurrency } from "@/lib/api";
import EmptyState from "@/components/EmptyState";
import { AlertTriangle } from "lucide-react";

function Skeleton({className = ""}: {className?: string}) {
  return <div className={`animate-pulse bg-white/10 rounded ${className}`} />;
}

export default function FYRollupPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getFYRollup()
      .then(setData)
      .catch((e: any) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const fys: string[] = data?.fys || data?.fiscal_years || [];
  const rows: any[] = data?.rows || [];
  const totals: any = data?.totals || {};

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">FY Rollup</h1>
        <p className="text-slate-400 text-sm mt-0.5">Budget, actuals, forecast and variance by fiscal year</p>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
          <AlertTriangle className="w-4 h-4" /> {error}
        </div>
      )}

      {loading ? (
        <div className="glass-card p-5 space-y-3">
          {Array.from({length: 6}).map((_, i) => <Skeleton key={i} className="h-12" />)}
        </div>
      ) : rows.length === 0 ? (
        <EmptyState />
      ) : (
        <div className="glass-card p-5 overflow-x-auto">
          <table className="w-full text-sm min-w-[800px]">
            <thead>
              <tr className="border-b border-white/10">
                <th className="text-left py-3 pr-4 text-xs text-slate-500 font-semibold uppercase tracking-wider">RU</th>
                {fys.map(fy => (
                  <th key={fy} colSpan={4} className="text-center py-3 px-2 text-xs text-slate-400 font-semibold uppercase tracking-wider border-l border-white/5">
                    {fy}
                  </th>
                ))}
              </tr>
              <tr className="border-b border-white/10">
                <th className="py-2 pr-4" />
                {fys.map(fy => (
                  ["Budget", "Actuals", "Forecast", "Variance"].map(col => (
                    <th key={`${fy}-${col}`} className="text-right py-2 px-1.5 text-xs text-slate-500 font-medium">{col}</th>
                  ))
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row: any) => (
                <tr key={row.ru_id} className="border-b border-white/5 hover:bg-white/5 transition-colors">
                  <td className="py-2.5 pr-4">
                    <p className="text-white font-medium">{row.name || row.ru_id}</p>
                    <p className="text-xs text-slate-500">{row.phase}</p>
                  </td>
                  {fys.map(fy => {
                    const fyData = row.fy_data?.[fy] || {};
                    const variance = (fyData.budget || 0) - (fyData.eac || fyData.forecast || 0);
                    return (
                      ["budget", "actuals", "forecast"].map(k => (
                        <td key={`${fy}-${k}`} className="text-right py-2.5 px-1.5 text-slate-300 text-xs">
                          {formatCurrency(fyData[k] || 0)}
                        </td>
                      )).concat([
                        <td key={`${fy}-var`} className={`text-right py-2.5 px-1.5 text-xs font-medium ${variance >= 0 ? "text-green-400" : "text-red-400"}`}>
                          {variance >= 0 ? "+" : ""}{formatCurrency(variance)}
                        </td>
                      ])
                    );
                  })}
                </tr>
              ))}
              {/* Totals row */}
              <tr className="border-t-2 border-white/20 bg-white/5 font-semibold">
                <td className="py-3 pr-4 text-white text-sm">TOTAL</td>
                {fys.map(fy => {
                  const t = totals[fy] || {};
                  const variance = (t.budget || 0) - (t.eac || t.forecast || 0);
                  return (
                    ["budget", "actuals", "forecast"].map(k => (
                      <td key={`tot-${fy}-${k}`} className="text-right py-3 px-1.5 text-white text-xs">
                        {formatCurrency(t[k] || 0)}
                      </td>
                    )).concat([
                      <td key={`tot-${fy}-var`} className={`text-right py-3 px-1.5 text-xs font-bold ${variance >= 0 ? "text-green-400" : "text-red-400"}`}>
                        {variance >= 0 ? "+" : ""}{formatCurrency(variance)}
                      </td>
                    ])
                  );
                })}
              </tr>
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
