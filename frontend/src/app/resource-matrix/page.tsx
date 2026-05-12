"use client";
import { useEffect, useState } from "react";
import { getResourceMatrix, getMatrixCell, formatCurrency } from "@/lib/api";
import EmptyState from "@/components/EmptyState";
import { AlertTriangle, X } from "lucide-react";

function Skeleton({className = ""}: {className?: string}) {
  return <div className={`animate-pulse bg-white/10 rounded ${className}`} />;
}

export default function ResourceMatrixPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [view, setView] = useState<"count" | "cost">("count");
  const [modal, setModal] = useState<{ruId: string; level: string} | null>(null);
  const [modalData, setModalData] = useState<any>(null);
  const [modalLoading, setModalLoading] = useState(false);

  useEffect(() => {
    getResourceMatrix()
      .then(setData)
      .catch((e: any) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const openCell = async (ruId: string, level: string) => {
    setModal({ruId, level});
    setModalData(null);
    setModalLoading(true);
    try {
      const d = await getMatrixCell(ruId, level);
      setModalData(d);
    } catch {
      setModalData(null);
    } finally {
      setModalLoading(false);
    }
  };

  const apiRows: any[] = data?.rows || [];
  const rus: string[] = apiRows.length ? apiRows.map(r => r.ru_id) : (data?.rus || []);
  const ruNames: Record<string, string> = Object.fromEntries(apiRows.map(r => [r.ru_id, r.name || r.ru_id]));
  const levels: string[] = data?.levels || [];
  const matrix: Record<string, Record<string, any>> = (() => {
    if (data?.matrix) return data.matrix;
    const m: Record<string, Record<string, any>> = {};
    apiRows.forEach(r => { m[r.ru_id] = r.levels || {}; });
    return m;
  })();

  const getCellVal = (ruId: string, level: string) => {
    const cell = matrix[ruId]?.[level];
    if (!cell) return {count: 0, cost: 0};
    return {count: cell.count || 0, cost: cell.cost || cell.total_cost || 0};
  };

  const maxCount = Math.max(...rus.flatMap(r => levels.map(l => getCellVal(r, l).count)), 1);
  const maxCost = Math.max(...rus.flatMap(r => levels.map(l => getCellVal(r, l).cost)), 1);

  const intensity = (val: number, max: number) => Math.min(1, val / max);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Resource Matrix</h1>
        <p className="text-slate-400 text-sm mt-0.5">Headcount and cost by RU × Level. Click any cell to drill down.</p>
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
          Cost
        </button>
      </div>

      {loading ? (
        <Skeleton className="h-80" />
      ) : rus.length === 0 ? (
        <EmptyState />
      ) : (
        <div className="glass-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-white/10">
                  <th className="text-left py-3 px-4 text-xs text-slate-500 font-semibold sticky left-0 bg-slate-900/80 min-w-40">RU</th>
                  {levels.map(l => (
                    <th key={l} className="text-center py-3 px-2 text-xs text-slate-500 font-semibold min-w-24">{l}</th>
                  ))}
                  <th className="text-right py-3 px-4 text-xs text-slate-500 font-semibold">Total</th>
                </tr>
              </thead>
              <tbody>
                {rus.map(ruId => {
                  const rowTotal = levels.reduce((s, l) => s + (view === "count" ? getCellVal(ruId, l).count : getCellVal(ruId, l).cost), 0);
                  return (
                    <tr key={ruId} className="border-b border-white/5">
                      <td className="py-2.5 px-4 text-slate-300 font-medium sticky left-0 bg-slate-900/80 backdrop-blur-sm text-xs">
                        <span className="text-slate-300">{ruNames[ruId] || ruId}</span>
                        <span className="block text-slate-600 font-mono text-[10px]">{ruId}</span>
                      </td>
                      {levels.map(l => {
                        const {count, cost} = getCellVal(ruId, l);
                        const val = view === "count" ? count : cost;
                        const inten = intensity(val, view === "count" ? maxCount : maxCost);
                        return (
                          <td key={l} className="py-1.5 px-1.5 text-center">
                            {val > 0 ? (
                              <button
                                onClick={() => openCell(ruId, l)}
                                className="w-full py-1.5 rounded-lg text-xs font-semibold transition-colors hover:ring-2 hover:ring-indigo-500/50"
                                style={{
                                  background: `rgba(99,102,241,${0.1 + inten * 0.6})`,
                                  color: inten > 0.5 ? "#fff" : "#a5b4fc",
                                }}
                              >
                                {view === "count" ? count : formatCurrency(cost)}
                              </button>
                            ) : (
                              <span className="text-slate-700 text-xs">—</span>
                            )}
                          </td>
                        );
                      })}
                      <td className="py-2.5 px-4 text-right font-semibold text-white text-xs">
                        {view === "count" ? rowTotal : formatCurrency(rowTotal)}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
              <tfoot>
                <tr className="border-t-2 border-white/20 bg-white/5">
                  <td className="py-3 px-4 text-xs font-bold text-white sticky left-0 bg-slate-800">TOTAL</td>
                  {levels.map(l => {
                    const colTotal = rus.reduce((s, r) => s + (view === "count" ? getCellVal(r, l).count : getCellVal(r, l).cost), 0);
                    return (
                      <td key={l} className="py-3 px-2 text-center text-xs font-bold text-white">
                        {view === "count" ? colTotal : formatCurrency(colTotal)}
                      </td>
                    );
                  })}
                  <td className="py-3 px-4 text-right text-xs font-bold text-white">
                    {view === "count"
                      ? rus.reduce((s, r) => s + levels.reduce((ls, l) => ls + getCellVal(r, l).count, 0), 0)
                      : formatCurrency(rus.reduce((s, r) => s + levels.reduce((ls, l) => ls + getCellVal(r, l).cost, 0), 0))}
                  </td>
                </tr>
              </tfoot>
            </table>
          </div>
        </div>
      )}

      {/* Modal */}
      {modal && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
          <div className="bg-slate-900 border border-white/10 rounded-xl w-full max-w-lg max-h-[80vh] overflow-y-auto">
            <div className="flex items-center justify-between p-5 border-b border-white/10">
              <div>
                <h3 className="text-base font-semibold text-white">{modal.ruId} · {modal.level}</h3>
                <p className="text-xs text-slate-500 mt-0.5">Resource drill-down</p>
              </div>
              <button onClick={() => setModal(null)} className="p-1.5 rounded-lg hover:bg-white/10 text-slate-400">
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="p-5">
              {modalLoading ? (
                <div className="space-y-2">{Array.from({length: 3}).map((_, i) => <div key={i} className="h-10 animate-pulse bg-white/10 rounded" />)}</div>
              ) : !modalData || !modalData.resources?.length ? (
                <p className="text-slate-500 text-sm">No resources found</p>
              ) : (
                <div className="space-y-2">
                  {modalData.resources.map((r: any, i: number) => (
                    <div key={i} className="bg-white/5 rounded-lg p-3">
                      <div className="flex items-center justify-between">
                        <div>
                          <p className="text-sm text-white font-medium">{r.name}</p>
                          <p className="text-xs text-slate-500">{r.enterprise_id} · {r.role}</p>
                        </div>
                        <div className="text-right">
                          <p className="text-xs text-slate-400">{r.country}</p>
                          <p className="text-xs text-indigo-400">${r.lcr?.toFixed(0)}/hr</p>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
