"use client";
import { useEffect, useState, useCallback } from "react";
import { getAllResources, getRUList, formatCurrency, Resource, RUSummary } from "@/lib/api";
import EmptyState from "@/components/EmptyState";
import { Search, AlertTriangle, Filter } from "lucide-react";

function Skeleton({className = ""}: {className?: string}) {
  return <div className={`animate-pulse bg-white/10 rounded ${className}`} />;
}

export default function ResourcesPage() {
  const [resources, setResources] = useState<Resource[]>([]);
  const [rus, setRus] = useState<RUSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [filterRU, setFilterRU] = useState("");
  const [filterStatus, setFilterStatus] = useState("");
  const [filterLevel, setFilterLevel] = useState("");
  const [filterCountry, setFilterCountry] = useState("");

  const fetchResources = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, string> = {};
      if (filterRU) params.ru_id = filterRU;
      if (filterStatus) params.status = filterStatus;
      if (filterLevel) params.level = filterLevel;
      if (filterCountry) params.country = filterCountry;
      const [r, ruList] = await Promise.all([
        getAllResources(Object.keys(params).length ? params : undefined),
        getRUList().catch(() => ({rus: []})),
      ]);
      setResources(r.resources || []);
      setRus(ruList.rus || []);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, [filterRU, filterStatus, filterLevel, filterCountry]);

  useEffect(() => { fetchResources(); }, [fetchResources]);

  const filtered = resources.filter(r => {
    if (!search) return true;
    const q = search.toLowerCase();
    return (
      r.name?.toLowerCase().includes(q) ||
      r.enterprise_id?.toLowerCase().includes(q) ||
      r.role?.toLowerCase().includes(q) ||
      r.ru_id?.toLowerCase().includes(q)
    );
  });

  const levels = [...new Set(resources.map(r => r.level).filter(Boolean))].sort();
  const countries = [...new Set(resources.map(r => r.country).filter(Boolean))].sort();
  const statuses = [...new Set(resources.map(r => r.status).filter(Boolean))].sort();

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Resources</h1>
          <p className="text-slate-400 text-sm mt-0.5">{filtered.length} of {resources.length} resources shown</p>
        </div>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
          <AlertTriangle className="w-4 h-4" /> {error}
        </div>
      )}

      {/* Filters */}
      <div className="glass-card p-4 flex flex-wrap gap-3">
        <div className="flex items-center gap-2 flex-1 min-w-48">
          <Search className="w-4 h-4 text-slate-400 flex-shrink-0" />
          <input
            type="text"
            placeholder="Search name, ID, role..."
            value={search}
            onChange={e => setSearch(e.target.value)}
            className="bg-transparent text-sm text-white placeholder-slate-500 outline-none flex-1"
          />
        </div>
        <select
          value={filterRU}
          onChange={e => setFilterRU(e.target.value)}
          className="bg-white/5 border border-white/10 rounded-lg px-3 py-1.5 text-sm text-slate-300 outline-none"
        >
          <option value="">All RUs</option>
          {rus.map(r => <option key={r.ru_id} value={r.ru_id}>{r.name || r.ru_id}</option>)}
        </select>
        <select
          value={filterStatus}
          onChange={e => setFilterStatus(e.target.value)}
          className="bg-white/5 border border-white/10 rounded-lg px-3 py-1.5 text-sm text-slate-300 outline-none"
        >
          <option value="">All Statuses</option>
          {statuses.map(s => <option key={s} value={s}>{s}</option>)}
        </select>
        <select
          value={filterLevel}
          onChange={e => setFilterLevel(e.target.value)}
          className="bg-white/5 border border-white/10 rounded-lg px-3 py-1.5 text-sm text-slate-300 outline-none"
        >
          <option value="">All Levels</option>
          {levels.map(l => <option key={l} value={l}>{l}</option>)}
        </select>
        <select
          value={filterCountry}
          onChange={e => setFilterCountry(e.target.value)}
          className="bg-white/5 border border-white/10 rounded-lg px-3 py-1.5 text-sm text-slate-300 outline-none"
        >
          <option value="">All Countries</option>
          {countries.map(c => <option key={c} value={c}>{c}</option>)}
        </select>
        <button
          onClick={() => { setFilterRU(""); setFilterStatus(""); setFilterLevel(""); setFilterCountry(""); setSearch(""); }}
          className="px-3 py-1.5 text-xs text-slate-400 hover:text-white transition-colors"
        >
          Clear
        </button>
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
                  <th className="text-left py-3 px-4 text-xs text-slate-500 font-semibold uppercase tracking-wider">Enterprise ID</th>
                  <th className="text-left py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Name</th>
                  <th className="text-left py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Role</th>
                  <th className="text-left py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Level</th>
                  <th className="text-left py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Country</th>
                  <th className="text-right py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">LCR/hr</th>
                  <th className="text-left py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Status</th>
                  <th className="text-left py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">RU</th>
                  <th className="text-left py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Start</th>
                  <th className="text-left py-3 px-4 text-xs text-slate-500 font-semibold uppercase tracking-wider">End</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map(r => (
                  <tr key={`${r.enterprise_id}-${r.ru_id}`} className="border-b border-white/5 hover:bg-white/5 transition-colors">
                    <td className="py-2.5 px-4 text-slate-300 font-mono text-xs">{r.enterprise_id}</td>
                    <td className="py-2.5 px-3">
                      <span className="text-white font-medium">{r.name}</span>
                      {r.is_subcontractor && (
                        <span className="ml-2 text-xs bg-purple-500/20 text-purple-400 border border-purple-500/30 px-1.5 py-0.5 rounded-full">SC</span>
                      )}
                    </td>
                    <td className="py-2.5 px-3 text-slate-400">{r.role}</td>
                    <td className="py-2.5 px-3">
                      <span className="text-xs bg-indigo-500/20 text-indigo-400 px-2 py-0.5 rounded-full">{r.level}</span>
                    </td>
                    <td className="py-2.5 px-3 text-slate-400">{r.country}</td>
                    <td className="py-2.5 px-3 text-right text-slate-300">${r.lcr?.toFixed(0)}</td>
                    <td className="py-2.5 px-3">
                      <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                        r.status === "Active" || r.status === "active"
                          ? "bg-green-500/20 text-green-400"
                          : r.status === "TBD" || r.status === "tbd"
                          ? "bg-amber-500/20 text-amber-400"
                          : "bg-slate-500/20 text-slate-400"
                      }`}>
                        {r.status}
                      </span>
                    </td>
                    <td className="py-2.5 px-3 text-slate-400 text-xs">{r.ru_id}</td>
                    <td className="py-2.5 px-3 text-slate-500 text-xs">{r.start_date}</td>
                    <td className="py-2.5 px-4 text-slate-500 text-xs">{r.end_date}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
