"use client";
import { useEffect, useState } from "react";
import { getRUList, getForecastForRU, previewForecast, saveForecastVersion, RUSummary } from "@/lib/api";
import EmptyState from "@/components/EmptyState";
import { Save, Eye, AlertTriangle, RefreshCw } from "lucide-react";

function Skeleton({className = ""}: {className?: string}) {
  return <div className={`animate-pulse bg-white/10 rounded ${className}`} />;
}

export default function ForecastInputPage() {
  const [rus, setRus] = useState<RUSummary[]>([]);
  const [selectedRU, setSelectedRU] = useState("");
  const [forecastData, setForecastData] = useState<any>(null);
  const [editedHours, setEditedHours] = useState<Record<string, Record<string, number>>>({});
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [previewing, setPreviewing] = useState(false);
  const [previewResult, setPreviewResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  useEffect(() => {
    getRUList()
      .then(r => setRus(r.rus || []))
      .catch(e => setError(e.message));
  }, []);

  const loadForecast = async (ruId: string) => {
    if (!ruId) return;
    setLoading(true);
    setError(null);
    setPreviewResult(null);
    try {
      const d = await getForecastForRU(ruId);
      setForecastData(d);
      // Init edited hours from forecast
      const init: Record<string, Record<string, number>> = {};
      if (d.resources) {
        for (const r of d.resources) {
          init[r.enterprise_id] = {...(r.forecast_hours || {})};
        }
      }
      setEditedHours(init);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const updateHours = (eid: string, month: string, val: number) => {
    setEditedHours(h => ({...h, [eid]: {...(h[eid] || {}), [month]: val}}));
  };

  const handlePreview = async () => {
    setPreviewing(true);
    try {
      const r = await previewForecast({ru_id: selectedRU, hours: editedHours});
      setPreviewResult(r);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setPreviewing(false);
    }
  };

  const handleSave = async () => {
    setSaving(true);
    setError(null);
    try {
      await saveForecastVersion({ru_id: selectedRU, hours: editedHours, label: `Manual edit ${new Date().toISOString().slice(0,10)}`});
      setSuccess("Forecast saved successfully");
      setTimeout(() => setSuccess(null), 3000);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  };

  const months: string[] = forecastData?.months || [];
  const resources: any[] = forecastData?.resources || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Forecast Input</h1>
        <p className="text-slate-400 text-sm mt-0.5">Edit resource forecast hours by month</p>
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

      {/* RU Selector */}
      <div className="glass-card p-4 flex flex-wrap items-center gap-4">
        <select
          value={selectedRU}
          onChange={e => { setSelectedRU(e.target.value); loadForecast(e.target.value); }}
          className="bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white outline-none min-w-52"
        >
          <option value="">— Select RU —</option>
          {rus.map(r => <option key={r.ru_id} value={r.ru_id}>{r.name || r.ru_id}</option>)}
        </select>
        {selectedRU && (
          <button onClick={() => loadForecast(selectedRU)} className="p-2 text-slate-400 hover:text-white">
            <RefreshCw className="w-4 h-4" />
          </button>
        )}
        <div className="ml-auto flex gap-2">
          <button
            onClick={handlePreview}
            disabled={!selectedRU || previewing}
            className="flex items-center gap-2 px-4 py-2 bg-white/10 hover:bg-white/15 text-slate-300 rounded-lg text-sm font-medium disabled:opacity-50 transition-colors"
          >
            <Eye className="w-4 h-4" />
            {previewing ? "Previewing..." : "Preview"}
          </button>
          <button
            onClick={handleSave}
            disabled={!selectedRU || saving}
            className="flex items-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-sm font-medium disabled:opacity-50 transition-colors"
          >
            <Save className="w-4 h-4" />
            {saving ? "Saving..." : "Save Version"}
          </button>
        </div>
      </div>

      {loading ? (
        <div className="glass-card p-5 space-y-2">
          {Array.from({length: 6}).map((_, i) => <Skeleton key={i} className="h-10" />)}
        </div>
      ) : !selectedRU ? (
        <EmptyState message="Select an RU to load forecast data" />
      ) : resources.length === 0 ? (
        <EmptyState message="No forecast data available for this RU" />
      ) : (
        <div className="glass-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-white/10">
                  <th className="text-left py-3 px-4 text-xs text-slate-500 font-semibold uppercase tracking-wider sticky left-0 bg-slate-900/80 backdrop-blur-sm min-w-48">Resource</th>
                  {months.map(m => (
                    <th key={m} className="text-center py-3 px-2 text-xs text-slate-500 font-medium min-w-20">{m}</th>
                  ))}
                  <th className="text-right py-3 px-4 text-xs text-slate-500 font-medium">Total</th>
                </tr>
              </thead>
              <tbody>
                {resources.map((r: any) => {
                  const hrs = editedHours[r.enterprise_id] || {};
                  const total = months.reduce((s, m) => s + (hrs[m] || 0), 0);
                  return (
                    <tr key={r.enterprise_id} className="border-b border-white/5 hover:bg-white/5">
                      <td className="py-2.5 px-4 sticky left-0 bg-slate-900/80 backdrop-blur-sm">
                        <p className="text-white font-medium text-xs">{r.name}</p>
                        <p className="text-slate-500 text-xs">{r.role} · {r.level}</p>
                      </td>
                      {months.map(m => (
                        <td key={m} className="py-1.5 px-1">
                          <input
                            type="number"
                            min={0}
                            max={200}
                            value={hrs[m] ?? ""}
                            onChange={e => updateHours(r.enterprise_id, m, +e.target.value)}
                            className="w-16 text-center bg-white/5 border border-white/10 rounded px-1 py-1 text-xs text-white outline-none focus:border-indigo-500/50 focus:bg-indigo-500/5"
                          />
                        </td>
                      ))}
                      <td className="py-2.5 px-4 text-right text-sm font-semibold text-indigo-400">{total}h</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Preview Result */}
      {previewResult && (
        <div className="glass-card p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Forecast Preview Impact</h3>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            <div>
              <p className="text-xs text-slate-500">Forecast Hours</p>
              <p className="text-lg font-bold text-white">{previewResult.total_hours?.toLocaleString() || "—"}</p>
            </div>
            <div>
              <p className="text-xs text-slate-500">Forecast Cost</p>
              <p className="text-lg font-bold text-indigo-400">
                {previewResult.total_cost ? `$${(previewResult.total_cost / 1000).toFixed(0)}K` : "—"}
              </p>
            </div>
            <div>
              <p className="text-xs text-slate-500">vs Current EAC</p>
              <p className={`text-lg font-bold ${(previewResult.eac_delta || 0) < 0 ? "text-green-400" : "text-amber-400"}`}>
                {previewResult.eac_delta != null
                  ? `${previewResult.eac_delta > 0 ? "+" : ""}$${(previewResult.eac_delta / 1000).toFixed(0)}K`
                  : "—"}
              </p>
            </div>
            <div>
              <p className="text-xs text-slate-500">Resources</p>
              <p className="text-lg font-bold text-white">{previewResult.resource_count || resources.length}</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
