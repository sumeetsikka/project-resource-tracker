"use client";
import { useState } from "react";
import { getEstimate, formatCurrency } from "@/lib/api";
import { Calculator, AlertTriangle } from "lucide-react";

export default function CostCalculatorPage() {
  const [form, setForm] = useState({role: "Developer", level: "Analyst", country: "IN", months: 6});
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const calculate = async () => {
    setLoading(true);
    setError(null);
    try {
      const r = await getEstimate({...form, months: Number(form.months)});
      setResult(r);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const ROLES = ["Developer", "Architect", "Analyst", "Tester", "Project Manager", "Business Analyst", "Data Engineer", "DevOps Engineer"];
  const LEVELS = ["Analyst", "Consultant", "Senior Consultant", "Manager", "Senior Manager", "Associate Director", "Director"];
  const COUNTRIES = ["IN", "US", "AU", "UK", "PH", "SG", "CA", "DE"];

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold text-white">Cost Calculator</h1>
        <p className="text-slate-400 text-sm mt-0.5">Estimate resource cost for any role, level and location</p>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
          <AlertTriangle className="w-4 h-4" /> {error}
        </div>
      )}

      <div className="glass-card p-6 space-y-5">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="text-xs text-slate-400 mb-1.5 block uppercase tracking-wider">Role</label>
            <select
              value={form.role}
              onChange={e => setForm(f => ({...f, role: e.target.value}))}
              className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2.5 text-sm text-white outline-none focus:border-indigo-500/50"
            >
              {ROLES.map(r => <option key={r} value={r}>{r}</option>)}
            </select>
          </div>
          <div>
            <label className="text-xs text-slate-400 mb-1.5 block uppercase tracking-wider">Level</label>
            <select
              value={form.level}
              onChange={e => setForm(f => ({...f, level: e.target.value}))}
              className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2.5 text-sm text-white outline-none focus:border-indigo-500/50"
            >
              {LEVELS.map(l => <option key={l} value={l}>{l}</option>)}
            </select>
          </div>
          <div>
            <label className="text-xs text-slate-400 mb-1.5 block uppercase tracking-wider">Country</label>
            <select
              value={form.country}
              onChange={e => setForm(f => ({...f, country: e.target.value}))}
              className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2.5 text-sm text-white outline-none focus:border-indigo-500/50"
            >
              {COUNTRIES.map(c => <option key={c} value={c}>{c}</option>)}
            </select>
          </div>
          <div>
            <label className="text-xs text-slate-400 mb-1.5 block uppercase tracking-wider">Duration (months)</label>
            <input
              type="number"
              min={1}
              max={60}
              value={form.months}
              onChange={e => setForm(f => ({...f, months: +e.target.value}))}
              className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2.5 text-sm text-white outline-none focus:border-indigo-500/50"
            />
          </div>
        </div>

        <button
          onClick={calculate}
          disabled={loading}
          className="flex items-center gap-2 w-full justify-center py-3 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-lg text-sm font-semibold transition-colors"
        >
          <Calculator className="w-4 h-4" />
          {loading ? "Calculating..." : "Calculate Cost"}
        </button>
      </div>

      {result && (
        <div className="space-y-4">
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
            <div className="glass-card p-4">
              <p className="text-xs text-slate-400 mb-1">Hourly Rate</p>
              <p className="text-xl font-bold text-white">{formatCurrency(result.hourly_rate || result.lcr || 0)}<span className="text-sm text-slate-500">/hr</span></p>
            </div>
            <div className="glass-card p-4">
              <p className="text-xs text-slate-400 mb-1">Monthly Cost</p>
              <p className="text-xl font-bold text-indigo-400">{formatCurrency(result.monthly_cost || 0)}</p>
            </div>
            <div className="glass-card p-4 sm:col-span-1 col-span-2">
              <p className="text-xs text-slate-400 mb-1">Total ({form.months}mo)</p>
              <p className="text-xl font-bold text-green-400">{formatCurrency(result.total_cost || 0)}</p>
            </div>
          </div>

          {result.by_fy && Object.keys(result.by_fy).length > 0 && (
            <div className="glass-card p-5">
              <h3 className="text-sm font-semibold text-white mb-3">Breakdown by Fiscal Year</h3>
              <div className="space-y-2">
                {Object.entries(result.by_fy).map(([fy, val]: any) => (
                  <div key={fy} className="flex items-center justify-between">
                    <span className="text-sm text-slate-400">{fy}</span>
                    <div className="flex items-center gap-4">
                      <div className="w-40 h-2 bg-white/10 rounded-full overflow-hidden">
                        <div
                          className="h-full bg-indigo-500 rounded-full"
                          style={{width: `${Math.min(100, (val / result.total_cost) * 100)}%`}}
                        />
                      </div>
                      <span className="text-sm text-white font-medium w-20 text-right">{formatCurrency(val)}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {result.assumptions && (
            <div className="glass-card p-4">
              <p className="text-xs text-slate-500 font-semibold uppercase tracking-wider mb-2">Assumptions</p>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                <div><span className="text-slate-500">Hours/month: </span><span className="text-slate-300">{result.assumptions.hours_per_month || 160}</span></div>
                <div><span className="text-slate-500">Location: </span><span className="text-slate-300">{form.country}</span></div>
                <div><span className="text-slate-500">Level: </span><span className="text-slate-300">{form.level}</span></div>
                <div><span className="text-slate-500">Currency: </span><span className="text-slate-300">USD</span></div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
