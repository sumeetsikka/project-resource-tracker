"use client";
import { useEffect, useState } from "react";
import { getVacancies, formatCurrency } from "@/lib/api";
import EmptyState from "@/components/EmptyState";
import { AlertTriangle, UserX } from "lucide-react";

function Skeleton({className = ""}: {className?: string}) {
  return <div className={`animate-pulse bg-white/10 rounded ${className}`} />;
}

export default function VacanciesPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getVacancies()
      .then(setData)
      .catch((e: any) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const vacancies: any[] = Array.isArray(data) ? data : (data?.vacancies || data?.resources || []);
  const totalEstCost = vacancies.reduce((s: number, v: any) => s + (v.estimated_cost || 0), 0);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Vacancies</h1>
        <p className="text-slate-400 text-sm mt-0.5">Open TBD and unfilled positions</p>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
          <AlertTriangle className="w-4 h-4" /> {error}
        </div>
      )}

      {!loading && vacancies.length > 0 && (
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
          <div className="glass-card p-4">
            <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Open Positions</p>
            <p className="text-2xl font-bold text-amber-400">{vacancies.length}</p>
          </div>
          <div className="glass-card p-4">
            <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Est. Cost Impact</p>
            <p className="text-2xl font-bold text-white">{formatCurrency(totalEstCost)}</p>
          </div>
          <div className="glass-card p-4">
            <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">RUs Affected</p>
            <p className="text-2xl font-bold text-white">{new Set(vacancies.map((v: any) => v.ru_id)).size}</p>
          </div>
        </div>
      )}

      {loading ? (
        <div className="glass-card p-5 space-y-2">
          {Array.from({length: 6}).map((_, i) => <Skeleton key={i} className="h-10" />)}
        </div>
      ) : vacancies.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-20">
          <div className="w-16 h-16 rounded-full bg-green-500/10 flex items-center justify-center mb-4">
            <UserX className="w-8 h-8 text-green-400" />
          </div>
          <p className="text-slate-400">No vacancies — all positions filled!</p>
        </div>
      ) : (
        <div className="glass-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-white/10">
                  <th className="text-left py-3 px-4 text-xs text-slate-500 font-semibold uppercase tracking-wider">Position</th>
                  <th className="text-left py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Role</th>
                  <th className="text-left py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Level</th>
                  <th className="text-left py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">RU</th>
                  <th className="text-left py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Start Date</th>
                  <th className="text-left py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Status</th>
                  <th className="text-right py-3 px-4 text-xs text-slate-500 font-semibold uppercase tracking-wider">Est. Cost</th>
                </tr>
              </thead>
              <tbody>
                {vacancies.map((v: any, i: number) => (
                  <tr key={i} className="border-b border-white/5 hover:bg-white/5">
                    <td className="py-2.5 px-4">
                      <p className="text-white font-medium">{v.name || v.enterprise_id || `Vacancy #${i + 1}`}</p>
                    </td>
                    <td className="py-2.5 px-3 text-slate-400">{v.role || "—"}</td>
                    <td className="py-2.5 px-3">
                      <span className="text-xs bg-indigo-500/20 text-indigo-400 px-2 py-0.5 rounded-full">{v.level || "—"}</span>
                    </td>
                    <td className="py-2.5 px-3 text-slate-400 text-xs">{v.ru_id}</td>
                    <td className="py-2.5 px-3 text-slate-500 text-xs">{v.start_date || "—"}</td>
                    <td className="py-2.5 px-3">
                      <span className="text-xs bg-amber-500/20 text-amber-400 border border-amber-500/30 px-2 py-0.5 rounded-full">
                        {v.status || "TBD"}
                      </span>
                    </td>
                    <td className="py-2.5 px-4 text-right font-medium text-amber-400">
                      {v.estimated_cost ? formatCurrency(v.estimated_cost) : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
              {totalEstCost > 0 && (
                <tfoot>
                  <tr className="border-t-2 border-white/20 bg-white/5">
                    <td colSpan={6} className="py-3 px-4 text-sm text-slate-400 font-semibold">Total Estimated Cost</td>
                    <td className="py-3 px-4 text-right font-bold text-white">{formatCurrency(totalEstCost)}</td>
                  </tr>
                </tfoot>
              )}
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
