"use client";
import { useEffect, useState } from "react";
import { getRUList, getTransferPreview, formatCurrency, RUSummary } from "@/lib/api";
import EmptyState from "@/components/EmptyState";
import { AlertTriangle, ArrowRight, Eye } from "lucide-react";

function Skeleton({className = ""}: {className?: string}) {
  return <div className={`animate-pulse bg-white/10 rounded ${className}`} />;
}

export default function BudgetTransferPage() {
  const [rus, setRus] = useState<RUSummary[]>([]);
  const [fromRU, setFromRU] = useState("");
  const [toRU, setToRU] = useState("");
  const [amount, setAmount] = useState(0);
  const [note, setNote] = useState("");
  const [preview, setPreview] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [previewing, setPreviewing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getRUList()
      .then(r => setRus(r.rus || []))
      .catch((e: any) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const handlePreview = async () => {
    if (!fromRU || !toRU || amount <= 0) { setError("Fill all fields with a positive amount"); return; }
    if (fromRU === toRU) { setError("From and To RU must be different"); return; }
    setPreviewing(true);
    setError(null);
    try {
      const r = await getTransferPreview({from_ru: fromRU, to_ru: toRU, amount, note});
      setPreview(r);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setPreviewing(false);
    }
  };

  const fromDetail = rus.find(r => r.ru_id === fromRU);
  const toDetail = rus.find(r => r.ru_id === toRU);

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold text-white">Budget Transfer</h1>
        <p className="text-slate-400 text-sm mt-0.5">Transfer budget between Reporting Units and preview variance impact</p>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
          <AlertTriangle className="w-4 h-4" /> {error}
          <button onClick={() => setError(null)} className="ml-auto underline text-xs">Dismiss</button>
        </div>
      )}

      <div className="glass-card p-6 space-y-5">
        <h2 className="text-base font-semibold text-white">Transfer Details</h2>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 items-end">
          <div>
            <label className="text-xs text-slate-400 uppercase tracking-wider mb-1.5 block">From RU</label>
            {loading ? <Skeleton className="h-10" /> : (
              <select
                value={fromRU}
                onChange={e => { setFromRU(e.target.value); setPreview(null); }}
                className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2.5 text-sm text-white outline-none focus:border-indigo-500/50"
              >
                <option value="">— Select —</option>
                {rus.map(r => <option key={r.ru_id} value={r.ru_id}>{r.name || r.ru_id}</option>)}
              </select>
            )}
          </div>

          <div className="flex items-end justify-center pb-2">
            <ArrowRight className="w-6 h-6 text-indigo-400" />
          </div>

          <div>
            <label className="text-xs text-slate-400 uppercase tracking-wider mb-1.5 block">To RU</label>
            {loading ? <Skeleton className="h-10" /> : (
              <select
                value={toRU}
                onChange={e => { setToRU(e.target.value); setPreview(null); }}
                className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2.5 text-sm text-white outline-none focus:border-indigo-500/50"
              >
                <option value="">— Select —</option>
                {rus.map(r => <option key={r.ru_id} value={r.ru_id}>{r.name || r.ru_id}</option>)}
              </select>
            )}
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="text-xs text-slate-400 uppercase tracking-wider mb-1.5 block">Amount ($)</label>
            <input
              type="number"
              min={0}
              step={1000}
              value={amount || ""}
              onChange={e => { setAmount(+e.target.value); setPreview(null); }}
              className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2.5 text-sm text-white outline-none focus:border-indigo-500/50"
              placeholder="e.g. 100000"
            />
          </div>
          <div>
            <label className="text-xs text-slate-400 uppercase tracking-wider mb-1.5 block">Note (optional)</label>
            <input
              type="text"
              value={note}
              onChange={e => setNote(e.target.value)}
              className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2.5 text-sm text-white outline-none focus:border-indigo-500/50"
              placeholder="Reason for transfer..."
            />
          </div>
        </div>

        <button
          onClick={handlePreview}
          disabled={previewing || !fromRU || !toRU || amount <= 0}
          className="flex items-center gap-2 px-6 py-2.5 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-lg text-sm font-semibold transition-colors"
        >
          <Eye className="w-4 h-4" />
          {previewing ? "Previewing..." : "Preview Transfer"}
        </button>
      </div>

      {/* Current state */}
      {fromDetail && toDetail && !preview && (
        <div className="grid grid-cols-2 gap-4">
          <div className="glass-card p-4">
            <p className="text-xs text-slate-500 mb-2">From: {fromDetail.name || fromDetail.ru_id}</p>
            <p className="text-sm text-slate-400">Budget: <span className="text-white font-medium">{formatCurrency(fromDetail.total_budget)}</span></p>
            <p className="text-sm text-slate-400">Variance: <span className={`font-medium ${fromDetail.variance >= 0 ? "text-green-400" : "text-red-400"}`}>{formatCurrency(fromDetail.variance)}</span></p>
          </div>
          <div className="glass-card p-4">
            <p className="text-xs text-slate-500 mb-2">To: {toDetail.name || toDetail.ru_id}</p>
            <p className="text-sm text-slate-400">Budget: <span className="text-white font-medium">{formatCurrency(toDetail.total_budget)}</span></p>
            <p className="text-sm text-slate-400">Variance: <span className={`font-medium ${toDetail.variance >= 0 ? "text-green-400" : "text-red-400"}`}>{formatCurrency(toDetail.variance)}</span></p>
          </div>
        </div>
      )}

      {/* Preview */}
      {preview && (
        <div className="glass-card p-5 space-y-4">
          <h2 className="text-base font-semibold text-white">Transfer Preview</h2>
          <div className="grid grid-cols-2 gap-4">
            {/* From RU */}
            <div className="space-y-3">
              <h3 className="text-sm text-slate-400 font-medium">From: {preview.from_ru?.name || fromRU}</h3>
              {[
                {label: "Budget Before", value: preview.from_ru?.budget_before, prev: true},
                {label: "Budget After", value: preview.from_ru?.budget_after},
                {label: "New Variance", value: preview.from_ru?.new_variance, isVar: true},
              ].map(item => (
                <div key={item.label} className="bg-white/5 rounded-lg p-3">
                  <p className="text-xs text-slate-500 mb-0.5">{item.label}</p>
                  <p className={`text-base font-semibold ${
                    item.isVar ? (item.value >= 0 ? "text-green-400" : "text-red-400") : "text-white"
                  }`}>
                    {item.value != null ? formatCurrency(item.value) : "—"}
                  </p>
                </div>
              ))}
            </div>
            {/* To RU */}
            <div className="space-y-3">
              <h3 className="text-sm text-slate-400 font-medium">To: {preview.to_ru?.name || toRU}</h3>
              {[
                {label: "Budget Before", value: preview.to_ru?.budget_before},
                {label: "Budget After", value: preview.to_ru?.budget_after},
                {label: "New Variance", value: preview.to_ru?.new_variance, isVar: true},
              ].map(item => (
                <div key={item.label} className="bg-white/5 rounded-lg p-3">
                  <p className="text-xs text-slate-500 mb-0.5">{item.label}</p>
                  <p className={`text-base font-semibold ${
                    item.isVar ? (item.value >= 0 ? "text-green-400" : "text-red-400") : "text-white"
                  }`}>
                    {item.value != null ? formatCurrency(item.value) : "—"}
                  </p>
                </div>
              ))}
            </div>
          </div>
          {preview.message && (
            <p className="text-sm text-slate-400 italic">{preview.message}</p>
          )}
        </div>
      )}
    </div>
  );
}
