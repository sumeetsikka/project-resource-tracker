"use client";
import { useEffect, useState } from "react";
import {
  getRUList, calculateScenario, saveScenario, getSavedScenarios,
  deleteScenario, formatCurrency, RUSummary
} from "@/lib/api";
import EmptyState from "@/components/EmptyState";
import { Plus, Trash2, AlertTriangle, Save, Play } from "lucide-react";

function Skeleton({className = ""}: {className?: string}) {
  return <div className={`animate-pulse bg-white/10 rounded-lg ${className}`} />;
}

interface Change {
  type: "add" | "remove" | "rate_change";
  enterprise_id?: string;
  name?: string;
  role?: string;
  level?: string;
  country?: string;
  hours_per_month?: number;
  new_rate?: number;
  months?: number;
}

export default function ScenariosPage() {
  const [rus, setRus] = useState<RUSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedRU, setSelectedRU] = useState("");
  const [changes, setChanges] = useState<Change[]>([]);
  const [preview, setPreview] = useState<any>(null);
  const [calculating, setCalculating] = useState(false);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState<any[]>([]);
  const [scenarioName, setScenarioName] = useState("");

  useEffect(() => {
    (async () => {
      try {
        const [r, s] = await Promise.all([
          getRUList(),
          getSavedScenarios().catch(() => ({scenarios: []})),
        ]);
        setRus(r.rus || []);
        setSaved(s.scenarios || s || []);
      } catch (e: any) {
        setError(e.message);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const addChange = () => {
    setChanges(c => [...c, {type: "add", role: "", level: "Analyst", country: "IN", hours_per_month: 160, months: 6}]);
  };

  const updateChange = (i: number, patch: Partial<Change>) => {
    setChanges(c => c.map((x, idx) => idx === i ? {...x, ...patch} : x));
  };

  const removeChange = (i: number) => {
    setChanges(c => c.filter((_, idx) => idx !== i));
  };

  const runCalculation = async () => {
    if (!selectedRU) { setError("Select an RU first"); return; }
    setCalculating(true);
    setError(null);
    try {
      const result = await calculateScenario({ru_id: selectedRU, changes});
      setPreview(result);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setCalculating(false);
    }
  };

  const handleSave = async () => {
    if (!scenarioName) { setError("Enter a scenario name"); return; }
    setSaving(true);
    try {
      await saveScenario({name: scenarioName, ru_id: selectedRU, changes, preview});
      const s = await getSavedScenarios().catch(() => ({scenarios: []}));
      setSaved((s as any).scenarios || s || []);
      setScenarioName("");
    } catch (e: any) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await deleteScenario(id);
      setSaved(s => s.filter((x: any) => x.id !== id && x.scenario_id !== id));
    } catch (e: any) {
      setError(e.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Scenarios</h1>
        <p className="text-slate-400 text-sm mt-0.5">Model what-if resource changes and see cost impact</p>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
          <AlertTriangle className="w-4 h-4" /> {error}
          <button onClick={() => setError(null)} className="ml-auto text-xs underline">Dismiss</button>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Builder */}
        <div className="glass-card p-5 space-y-4">
          <h2 className="text-base font-semibold text-white">Scenario Builder</h2>

          <div>
            <label className="text-xs text-slate-400 mb-1 block">Select RU</label>
            {loading ? <Skeleton className="h-9" /> : (
              <select
                value={selectedRU}
                onChange={e => setSelectedRU(e.target.value)}
                className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white outline-none"
              >
                <option value="">— Choose RU —</option>
                {rus.map(r => <option key={r.ru_id} value={r.ru_id}>{r.name || r.ru_id}</option>)}
              </select>
            )}
          </div>

          <div>
            <div className="flex items-center justify-between mb-2">
              <label className="text-xs text-slate-400">Resource Changes</label>
              <button onClick={addChange} className="flex items-center gap-1 text-xs text-indigo-400 hover:text-indigo-300">
                <Plus className="w-3 h-3" /> Add Change
              </button>
            </div>
            {changes.length === 0 && (
              <p className="text-xs text-slate-600 italic">No changes yet. Click "Add Change" to start.</p>
            )}
            <div className="space-y-3">
              {changes.map((c, i) => (
                <div key={i} className="bg-white/5 rounded-lg p-3 space-y-2">
                  <div className="flex items-center justify-between">
                    <select
                      value={c.type}
                      onChange={e => updateChange(i, {type: e.target.value as any})}
                      className="bg-white/5 border border-white/10 rounded px-2 py-1 text-xs text-white outline-none"
                    >
                      <option value="add">Add Resource</option>
                      <option value="remove">Remove Resource</option>
                      <option value="rate_change">Rate Change</option>
                    </select>
                    <button onClick={() => removeChange(i)} className="text-red-400 hover:text-red-300">
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                  {c.type === "add" && (
                    <div className="grid grid-cols-2 gap-2">
                      <input placeholder="Role" value={c.role || ""} onChange={e => updateChange(i, {role: e.target.value})}
                        className="bg-white/5 border border-white/10 rounded px-2 py-1 text-xs text-white outline-none" />
                      <input placeholder="Level" value={c.level || ""} onChange={e => updateChange(i, {level: e.target.value})}
                        className="bg-white/5 border border-white/10 rounded px-2 py-1 text-xs text-white outline-none" />
                      <input placeholder="Country (IN/US...)" value={c.country || ""} onChange={e => updateChange(i, {country: e.target.value})}
                        className="bg-white/5 border border-white/10 rounded px-2 py-1 text-xs text-white outline-none" />
                      <input placeholder="Hours/month" type="number" value={c.hours_per_month || ""} onChange={e => updateChange(i, {hours_per_month: +e.target.value})}
                        className="bg-white/5 border border-white/10 rounded px-2 py-1 text-xs text-white outline-none" />
                      <input placeholder="Months" type="number" value={c.months || ""} onChange={e => updateChange(i, {months: +e.target.value})}
                        className="bg-white/5 border border-white/10 rounded px-2 py-1 text-xs text-white outline-none col-span-2" />
                    </div>
                  )}
                  {c.type === "remove" && (
                    <input placeholder="Enterprise ID to remove" value={c.enterprise_id || ""} onChange={e => updateChange(i, {enterprise_id: e.target.value})}
                      className="w-full bg-white/5 border border-white/10 rounded px-2 py-1 text-xs text-white outline-none" />
                  )}
                  {c.type === "rate_change" && (
                    <div className="grid grid-cols-2 gap-2">
                      <input placeholder="Enterprise ID" value={c.enterprise_id || ""} onChange={e => updateChange(i, {enterprise_id: e.target.value})}
                        className="bg-white/5 border border-white/10 rounded px-2 py-1 text-xs text-white outline-none" />
                      <input placeholder="New Rate ($/hr)" type="number" value={c.new_rate || ""} onChange={e => updateChange(i, {new_rate: +e.target.value})}
                        className="bg-white/5 border border-white/10 rounded px-2 py-1 text-xs text-white outline-none" />
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          <button
            onClick={runCalculation}
            disabled={calculating || !selectedRU}
            className="flex items-center gap-2 w-full justify-center px-4 py-2.5 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-lg text-sm font-medium transition-colors"
          >
            <Play className="w-4 h-4" />
            {calculating ? "Calculating..." : "Calculate Impact"}
          </button>
        </div>

        {/* Preview */}
        <div className="glass-card p-5 space-y-4">
          <h2 className="text-base font-semibold text-white">Impact Preview</h2>
          {!preview ? (
            <EmptyState message="Run a calculation to see impact" />
          ) : (
            <div className="space-y-4">
              <div className="grid grid-cols-3 gap-3">
                {[
                  {label: "Before EAC", value: formatCurrency(preview.baseline_eac || 0), color: "text-slate-300"},
                  {label: "After EAC", value: formatCurrency(preview.new_eac || 0), color: "text-white"},
                  {label: "Delta", value: formatCurrency((preview.new_eac || 0) - (preview.baseline_eac || 0)), color: (preview.new_eac || 0) > (preview.baseline_eac || 0) ? "text-red-400" : "text-green-400"},
                ].map(item => (
                  <div key={item.label} className="bg-white/5 rounded-lg p-3">
                    <p className="text-xs text-slate-500 mb-1">{item.label}</p>
                    <p className={`text-lg font-bold ${item.color}`}>{item.value}</p>
                  </div>
                ))}
              </div>
              {preview.headcount_delta !== undefined && (
                <div className="bg-white/5 rounded-lg p-3">
                  <p className="text-xs text-slate-500 mb-1">Headcount Change</p>
                  <p className={`text-base font-semibold ${preview.headcount_delta > 0 ? "text-green-400" : preview.headcount_delta < 0 ? "text-amber-400" : "text-slate-300"}`}>
                    {preview.headcount_delta > 0 ? "+" : ""}{preview.headcount_delta} resources
                  </p>
                </div>
              )}
              {preview.monthly_impact && (
                <div>
                  <p className="text-xs text-slate-500 mb-2">Monthly Cost Impact</p>
                  <div className="space-y-1">
                    {Object.entries(preview.monthly_impact).slice(0, 6).map(([month, delta]: any) => (
                      <div key={month} className="flex items-center justify-between text-xs">
                        <span className="text-slate-400">{month}</span>
                        <span className={delta > 0 ? "text-red-400" : "text-green-400"}>
                          {delta > 0 ? "+" : ""}{formatCurrency(delta)}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <div className="flex gap-2">
                <input
                  placeholder="Scenario name..."
                  value={scenarioName}
                  onChange={e => setScenarioName(e.target.value)}
                  className="flex-1 bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white outline-none placeholder-slate-500"
                />
                <button
                  onClick={handleSave}
                  disabled={saving}
                  className="flex items-center gap-1.5 px-4 py-2 bg-green-600/80 hover:bg-green-600 text-white text-sm rounded-lg font-medium transition-colors disabled:opacity-50"
                >
                  <Save className="w-3.5 h-3.5" />
                  {saving ? "Saving..." : "Save"}
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Saved Scenarios */}
      <div className="glass-card p-5">
        <h2 className="text-base font-semibold text-white mb-4">Saved Scenarios</h2>
        {saved.length === 0 ? (
          <EmptyState message="No saved scenarios yet" />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-white/10">
                  <th className="text-left py-2 pr-3 text-xs text-slate-500 font-medium">Name</th>
                  <th className="text-left py-2 px-3 text-xs text-slate-500 font-medium">RU</th>
                  <th className="text-right py-2 px-3 text-xs text-slate-500 font-medium">Changes</th>
                  <th className="text-right py-2 px-3 text-xs text-slate-500 font-medium">EAC Delta</th>
                  <th className="text-left py-2 px-3 text-xs text-slate-500 font-medium">Created</th>
                  <th className="py-2 pl-3" />
                </tr>
              </thead>
              <tbody>
                {saved.map((s: any) => (
                  <tr key={s.id || s.scenario_id} className="border-b border-white/5 hover:bg-white/5">
                    <td className="py-2.5 pr-3 text-white font-medium">{s.name}</td>
                    <td className="py-2.5 px-3 text-slate-400">{s.ru_id}</td>
                    <td className="py-2.5 px-3 text-right text-slate-400">{(s.changes || []).length}</td>
                    <td className={`py-2.5 px-3 text-right font-medium ${(s.eac_delta || 0) > 0 ? "text-red-400" : "text-green-400"}`}>
                      {s.eac_delta ? formatCurrency(s.eac_delta) : "—"}
                    </td>
                    <td className="py-2.5 px-3 text-slate-500 text-xs">{s.created_at || s.timestamp || "—"}</td>
                    <td className="py-2.5 pl-3">
                      <button
                        onClick={() => handleDelete(s.id || s.scenario_id)}
                        className="text-red-400 hover:text-red-300 transition-colors"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
