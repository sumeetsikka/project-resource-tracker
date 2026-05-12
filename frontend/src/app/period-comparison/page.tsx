"use client";
import { useState } from "react";
import { getPeriodComparison, formatCurrency, formatPercent } from "@/lib/api";
import EmptyState from "@/components/EmptyState";
import { AlertTriangle, GitCompare } from "lucide-react";

export default function PeriodComparisonPage() {
  const [month1, setMonth1] = useState("");
  const [month2, setMonth2] = useState("");
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const compare = async () => {
    if (!month1 || !month2) { setError("Select both months"); return; }
    setLoading(true);
    setError(null);
    try {
      const d = await getPeriodComparison(month1, month2);
      setData(d);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const rows: any[] = data?.rows || data?.comparison || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Period Comparison</h1>
        <p className="text-slate-400 text-sm mt-0.5">Compare RU metrics between two months</p>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
          <AlertTriangle className="w-4 h-4" /> {error}
        </div>
      )}

      <div className="glass-card p-5 flex flex-wrap items-end gap-4">
        <div>
          <label className="text-xs text-slate-400 uppercase tracking-wider mb-1.5 block">Month 1</label>
          <input
            type="month"
            value={month1}
            onChange={e => setMonth1(e.target.value)}
            className="bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white outline-none focus:border-indigo-500/50"
          />
        </div>
        <div>
          <label className="text-xs text-slate-400 uppercase tracking-wider mb-1.5 block">Month 2</label>
          <input
            type="month"
            value={month2}
            onChange={e => setMonth2(e.target.value)}
            className="bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white outline-none focus:border-indigo-500/50"
          />
        </div>
        <button
          onClick={compare}
          disabled={loading}
          className="flex items-center gap-2 px-5 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-sm font-medium disabled:opacity-50 transition-colors"
        >
          <GitCompare className="w-4 h-4" />
          {loading ? "Comparing..." : "Compare"}
        </button>
      </div>

      {!data ? (
        <EmptyState message="Select two months and click Compare" />
      ) : rows.length === 0 ? (
        <EmptyState message="No comparison data available" />
      ) : (
        <div className="glass-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-white/10">
                  <th className="text-left py-3 px-4 text-xs text-slate-500 font-semibold uppercase tracking-wider">RU</th>
                  <th colSpan={3} className="text-center py-3 px-3 text-xs text-indigo-400 font-semibold border-l border-white/5">{month1}</th>
                  <th colSpan={3} className="text-center py-3 px-3 text-xs text-purple-400 font-semibold border-l border-white/5">{month2}</th>
                  <th colSpan={2} className="text-center py-3 px-3 text-xs text-slate-500 font-semibold border-l border-white/5">Change</th>
                </tr>
                <tr className="border-b border-white/10">
                  <th className="py-2 px-4" />
                  {["Actuals", "EAC", "Variance"].map(h => (
                    <th key={`m1-${h}`} className="text-right py-2 px-2 text-xs text-slate-600 font-medium">{h}</th>
                  ))}
                  {["Actuals", "EAC", "Variance"].map(h => (
                    <th key={`m2-${h}`} className="text-right py-2 px-2 text-xs text-slate-600 font-medium">{h}</th>
                  ))}
                  <th className="text-right py-2 px-2 text-xs text-slate-600 font-medium">EAC Δ</th>
                  <th className="text-right py-2 px-4 text-xs text-slate-600 font-medium">Var Δ</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row: any) => {
                  const m1 = row.month1 || row[month1] || {};
                  const m2 = row.month2 || row[month2] || {};
                  const eacDelta = (m2.eac || 0) - (m1.eac || 0);
                  const varDelta = (m2.variance || 0) - (m1.variance || 0);
                  return (
                    <tr key={row.ru_id} className="border-b border-white/5 hover:bg-white/5">
                      <td className="py-2.5 px-4 text-white font-medium">{row.name || row.ru_id}</td>
                      <td className="py-2.5 px-2 text-right text-slate-400 text-xs">{formatCurrency(m1.actuals || 0)}</td>
                      <td className="py-2.5 px-2 text-right text-slate-400 text-xs">{formatCurrency(m1.eac || 0)}</td>
                      <td className={`py-2.5 px-2 text-right text-xs font-medium ${(m1.variance || 0) >= 0 ? "text-green-400" : "text-red-400"}`}>
                        {formatCurrency(m1.variance || 0)}
                      </td>
                      <td className="py-2.5 px-2 text-right text-slate-400 text-xs">{formatCurrency(m2.actuals || 0)}</td>
                      <td className="py-2.5 px-2 text-right text-slate-400 text-xs">{formatCurrency(m2.eac || 0)}</td>
                      <td className={`py-2.5 px-2 text-right text-xs font-medium ${(m2.variance || 0) >= 0 ? "text-green-400" : "text-red-400"}`}>
                        {formatCurrency(m2.variance || 0)}
                      </td>
                      <td className={`py-2.5 px-2 text-right text-xs font-bold ${eacDelta > 0 ? "text-red-400" : eacDelta < 0 ? "text-green-400" : "text-slate-400"}`}>
                        {eacDelta !== 0 ? `${eacDelta > 0 ? "+" : ""}${formatCurrency(eacDelta)}` : "—"}
                      </td>
                      <td className={`py-2.5 px-4 text-right text-xs font-bold ${varDelta > 0 ? "text-green-400" : varDelta < 0 ? "text-red-400" : "text-slate-400"}`}>
                        {varDelta !== 0 ? `${varDelta > 0 ? "+" : ""}${formatCurrency(varDelta)}` : "—"}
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
