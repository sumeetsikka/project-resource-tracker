"use client";
import { useEffect, useState } from "react";
import { getAllResources, Resource } from "@/lib/api";
import EmptyState from "@/components/EmptyState";
import { AlertTriangle, Network } from "lucide-react";

function Skeleton({className = ""}: {className?: string}) {
  return <div className={`animate-pulse bg-white/10 rounded ${className}`} />;
}

export default function DependenciesPage() {
  const [resources, setResources] = useState<Resource[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getAllResources()
      .then(r => setResources(r.resources || []))
      .catch((e: any) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  // Group by enterprise_id, find those appearing in multiple RUs
  const grouped: Record<string, {resource: Resource; rus: string[]}> = {};
  for (const r of resources) {
    if (!grouped[r.enterprise_id]) {
      grouped[r.enterprise_id] = {resource: r, rus: []};
    }
    if (!grouped[r.enterprise_id].rus.includes(r.ru_id)) {
      grouped[r.enterprise_id].rus.push(r.ru_id);
    }
  }

  const shared = Object.values(grouped)
    .filter(g => g.rus.length > 1)
    .sort((a, b) => b.rus.length - a.rus.length);

  const allCrossRU = Object.values(grouped).filter(g => g.rus.length > 1).length;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Dependencies</h1>
        <p className="text-slate-400 text-sm mt-0.5">Resources shared across multiple Reporting Units</p>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
          <AlertTriangle className="w-4 h-4" /> {error}
        </div>
      )}

      {!loading && (
        <div className="grid grid-cols-3 gap-4">
          <div className="glass-card p-4">
            <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Total Resources</p>
            <p className="text-2xl font-bold text-white">{resources.length}</p>
          </div>
          <div className="glass-card p-4">
            <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Cross-RU Resources</p>
            <p className="text-2xl font-bold text-amber-400">{allCrossRU}</p>
          </div>
          <div className="glass-card p-4">
            <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Max RUs (single)</p>
            <p className="text-2xl font-bold text-indigo-400">{shared.length > 0 ? shared[0].rus.length : 0}</p>
          </div>
        </div>
      )}

      {loading ? (
        <div className="glass-card p-5 space-y-2">
          {Array.from({length: 6}).map((_, i) => <Skeleton key={i} className="h-16" />)}
        </div>
      ) : shared.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-20">
          <div className="w-16 h-16 rounded-full bg-green-500/10 flex items-center justify-center mb-4">
            <Network className="w-8 h-8 text-green-400" />
          </div>
          <p className="text-slate-400">No cross-RU resource dependencies found</p>
          <p className="text-slate-600 text-sm mt-1">All resources are assigned to a single RU</p>
        </div>
      ) : (
        <div className="glass-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-white/10">
                  <th className="text-left py-3 px-4 text-xs text-slate-500 font-semibold uppercase tracking-wider">Resource</th>
                  <th className="text-left py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">Role / Level</th>
                  <th className="text-center py-3 px-3 text-xs text-slate-500 font-semibold uppercase tracking-wider">RU Count</th>
                  <th className="text-left py-3 px-4 text-xs text-slate-500 font-semibold uppercase tracking-wider">Reporting Units</th>
                </tr>
              </thead>
              <tbody>
                {shared.map(({resource: r, rus}) => (
                  <tr key={r.enterprise_id} className="border-b border-white/5 hover:bg-white/5">
                    <td className="py-2.5 px-4">
                      <p className="text-white font-medium">{r.name}</p>
                      <p className="text-xs text-slate-500 font-mono">{r.enterprise_id}</p>
                    </td>
                    <td className="py-2.5 px-3">
                      <p className="text-slate-300 text-xs">{r.role}</p>
                      <span className="text-xs bg-indigo-500/20 text-indigo-400 px-1.5 py-0.5 rounded-full">{r.level}</span>
                    </td>
                    <td className="py-2.5 px-3 text-center">
                      <span className="text-sm font-bold text-amber-400">{rus.length}</span>
                    </td>
                    <td className="py-2.5 px-4">
                      <div className="flex flex-wrap gap-1">
                        {rus.map(ruId => (
                          <span key={ruId} className="text-xs bg-white/5 border border-white/10 px-2 py-0.5 rounded-full text-slate-400">
                            {ruId}
                          </span>
                        ))}
                      </div>
                    </td>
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
