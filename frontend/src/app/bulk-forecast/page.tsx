"use client";
import { useEffect, useState } from "react";
import { getRUList, bulkPreviewForecast, saveForecastVersion, formatCurrency, RUSummary } from "@/lib/api";
import EmptyState from "@/components/EmptyState";
import { AlertTriangle, Eye, Save } from "lucide-react";

function Skeleton({className = ""}: {className?: string}) {
  return <div className={`animate-pulse bg-white/10 rounded ${className}`} />;
}

export default function BulkForecastPage() {
  const [rus, setRus] = useState<RUSummary[]>([]);
  const [selectedRUs, setSelectedRUs] = useState<string[]>([]);
  const [adjustType, setAdjustType] = useState<"percent" | "absolute">("percent");
  const [adjustValue, setAdjustValue] = useState(0);
  const [startMonth, setStartMonth] = useState("");
  const [endMonth, setEndMonth] = useState("");
  const [preview, setPreview] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [previewing, setPreviewing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  useEffect(() => {
    getRUList()
      .then(r => { setRus(r.rus || []); setSelectedRUs((r.rus || []).map((x: RUSummary) => x.ru_id)); })
      .catch((e: any) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const toggleRU = (ruId: string) => {
    setSelectedRUs(s => s.includes(ruId) ? s.filter(x => x !== ruId) : [...s, ruId]);
  };

  const handlePreview = async () => {
    if (selectedRUs.length === 0) { setError("Select at least one RU"); return; }
    setPreviewing(true);
    setError(null);
    try {
      const r = await bulkPreviewForecast({
        ru_ids: selectedRUs,
        adjustment_type: adjustType,
        adjustment_value: adjustValue,
        start_month: startMonth || undefined,
        end_month: endMonth || undefined,
      });
      setPreview(r);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setPreviewing(false);
    }
  };

  const handleSave = async () => {
    if (!preview) { setError("Preview first before saving"); return; }
    setSaving(true);
    try {
      for (const ruId of selectedRUs) {
        await saveForecastVersion({
          ru_id: ruId,
          label: `Bulk ${adjustType} ${adjustValue > 0 ? "+" : ""}${adjustValue}${adjustType === "percent" ? "%" : ""} ${new Date().toISOString().slice(0, 10)}`,
          adjustment_type: adjustType,
          adjustment_value: adjustValue,
          start_month: startMonth || undefined,
          end_month: endMonth || undefined,
        });
      }
      setSuccess(`Saved forecast adjustments for ${selectedRUs.length} RUs`);
      setPreview(null);
      setTimeout(() => setSuccess(null), 4000);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Bulk Forecast</h1>
        <p className="text-slate-400 text-sm mt-0.5">Apply a single adjustment to multiple RUs at once</p>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
          <AlertTriangle className="w-4 h-4" /> {error}
          <button onClick={() => setError(null)} className="ml-auto underline text-xs">Dismiss</button>
        </div>
      )}
      {success && (
        <div className="p-4 bg-green-500/10 border border-green-500/30 rounded-xl text-green-400 text-sm">{success}</div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Config */}
        <div className="lg:col-span-2 space-y-4">
          <div className="glass-card p-5 space-y-4">
            <h2 className="text-base font-semibold text-white">Adjustment Settings</h2>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="text-xs text-slate-400 uppercase tracking-wider mb-1.5 block">Adjustment Type</label>
                <div className="flex gap-2">
                  <button
                    onClick={() => setAdjustType("percent")}
                    className={`flex-1 py-2 rounded-lg text-sm font-medium transition-colors ${adjustType === "percent" ? "bg-indigo-600 text-white" : "bg-white/5 text-slate-400 hover:bg-white/10"}`}
                  >
                    % Change
                  </button>
                  <button
                    onClick={() => setAdjustType("absolute")}
                    className={`flex-1 py-2 rounded-lg text-sm font-medium transition-colors ${adjustType === "absolute" ? "bg-indigo-600 text-white" : "bg-white/5 text-slate-400 hover:bg-white/10"}`}
                  >
                    $ Absolute
                  </button>
                </div>
              </div>
              <div>
                <label className="text-xs text-slate-400 uppercase tracking-wider mb-1.5 block">
                  Value ({adjustType === "percent" ? "%" : "$"})
                </label>
                <input
                  type="number"
                  value={adjustValue}
                  onChange={e => setAdjustValue(+e.target.value)}
                  className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white outline-none focus:border-indigo-500/50"
                  placeholder={adjustType === "percent" ? "e.g. -5 for -5%" : "e.g. 50000"}
                />
              </div>
              <div>
                <label className="text-xs text-slate-400 uppercase tracking-wider mb-1.5 block">Start Month (optional)</label>
                <input
                  type="month"
                  value={startMonth}
                  onChange={e => setStartMonth(e.target.value)}
                  className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white outline-none focus:border-indigo-500/50"
                />
              </div>
              <div>
                <label className="text-xs text-slate-400 uppercase tracking-wider mb-1.5 block">End Month (optional)</label>
                <input
                  type="month"
                  value={endMonth}
                  onChange={e => setEndMonth(e.target.value)}
                  className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white outline-none focus:border-indigo-500/50"
                />
              </div>
            </div>

            <div className="flex gap-3">
              <button
                onClick={handlePreview}
                disabled={previewing}
                className="flex items-center gap-2 px-5 py-2.5 bg-white/10 hover:bg-white/15 text-slate-300 rounded-lg text-sm font-medium disabled:opacity-50 transition-colors"
              >
                <Eye className="w-4 h-4" />
                {previewing ? "Previewing..." : "Preview Impact"}
              </button>
              <button
                onClick={handleSave}
                disabled={saving || !preview}
                className="flex items-center gap-2 px-5 py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-sm font-medium disabled:opacity-50 transition-colors"
              >
                <Save className="w-4 h-4" />
                {saving ? "Saving..." : "Save All"}
              </button>
            </div>
          </div>

          {/* Preview results */}
          {preview && (
            <div className="glass-card p-5">
              <h2 className="text-base font-semibold text-white mb-4">Preview Results</h2>
              <div className="grid grid-cols-3 gap-4 mb-4">
                <div className="bg-white/5 rounded-lg p-3">
                  <p className="text-xs text-slate-500">Total EAC Before</p>
                  <p className="text-lg font-bold text-white">{formatCurrency(preview.total_before || 0)}</p>
                </div>
                <div className="bg-white/5 rounded-lg p-3">
                  <p className="text-xs text-slate-500">Total EAC After</p>
                  <p className="text-lg font-bold text-indigo-400">{formatCurrency(preview.total_after || 0)}</p>
                </div>
                <div className="bg-white/5 rounded-lg p-3">
                  <p className="text-xs text-slate-500">Net Change</p>
                  <p className={`text-lg font-bold ${(preview.net_change || 0) < 0 ? "text-green-400" : "text-red-400"}`}>
                    {(preview.net_change || 0) > 0 ? "+" : ""}{formatCurrency(preview.net_change || 0)}
                  </p>
                </div>
              </div>
              {preview.ru_impacts && (
                <div className="space-y-1 max-h-60 overflow-y-auto">
                  {Object.entries(preview.ru_impacts).map(([ruId, impact]: any) => (
                    <div key={ruId} className="flex items-center justify-between py-1.5 border-b border-white/5 text-xs">
                      <span className="text-slate-400">{ruId}</span>
                      <div className="flex items-center gap-4">
                        <span className="text-slate-500">{formatCurrency(impact.before || 0)}</span>
                        <span className="text-slate-600">→</span>
                        <span className="text-white">{formatCurrency(impact.after || 0)}</span>
                        <span className={`font-medium w-16 text-right ${(impact.delta || 0) < 0 ? "text-green-400" : "text-red-400"}`}>
                          {(impact.delta || 0) > 0 ? "+" : ""}{formatCurrency(impact.delta || 0)}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* RU Selector */}
        <div className="glass-card p-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold text-white">Select RUs</h2>
            <div className="flex gap-2">
              <button onClick={() => setSelectedRUs(rus.map(r => r.ru_id))} className="text-xs text-indigo-400 hover:text-indigo-300">All</button>
              <button onClick={() => setSelectedRUs([])} className="text-xs text-slate-500 hover:text-slate-400">None</button>
            </div>
          </div>
          {loading ? (
            <div className="space-y-2">{Array.from({length: 6}).map((_, i) => <Skeleton key={i} className="h-8" />)}</div>
          ) : (
            <div className="space-y-1 max-h-80 overflow-y-auto">
              {rus.map(r => (
                <label key={r.ru_id} className="flex items-center gap-2.5 px-2 py-2 rounded-lg hover:bg-white/5 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={selectedRUs.includes(r.ru_id)}
                    onChange={() => toggleRU(r.ru_id)}
                    className="accent-indigo-500"
                  />
                  <div className="flex-1 min-w-0">
                    <p className="text-xs text-white truncate">{r.name || r.ru_id}</p>
                    <div className="flex items-center gap-1 mt-0.5">
                      <span className={`w-1.5 h-1.5 rounded-full ${r.status === "green" ? "bg-green-400" : r.status === "amber" ? "bg-amber-400" : "bg-red-400"}`} />
                      <span className="text-xs text-slate-500">{r.ru_id}</span>
                    </div>
                  </div>
                </label>
              ))}
            </div>
          )}
          <p className="text-xs text-slate-600 mt-2">{selectedRUs.length} of {rus.length} selected</p>
        </div>
      </div>
    </div>
  );
}
