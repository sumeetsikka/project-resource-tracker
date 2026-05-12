"use client";
import { useEffect, useState } from "react";
import { getRUList, getHealthScores, formatCurrency, formatPercent, RUSummary, HealthScore } from "@/lib/api";
import HealthBadge from "@/components/HealthBadge";
import EmptyState from "@/components/EmptyState";
import Link from "next/link";
import { AlertTriangle } from "lucide-react";

function Skeleton({className = ""}: {className?: string}) {
  return <div className={`animate-pulse bg-white/10 rounded-xl ${className}`} />;
}

export default function TrafficLightPage() {
  const [rus, setRus] = useState<RUSummary[]>([]);
  const [scores, setScores] = useState<Map<string, HealthScore>>(new Map());
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<"all" | "red" | "amber" | "green">("all");

  useEffect(() => {
    (async () => {
      try {
        const [r, hs] = await Promise.all([getRUList(), getHealthScores().catch(() => ({scores: []}))]);
        setRus(r.rus || []);
        const m = new Map<string, HealthScore>();
        (hs.scores || []).forEach((s: HealthScore) => m.set(s.ru_id, s));
        setScores(m);
      } catch (e: any) {
        setError(e.message);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const filtered = filter === "all" ? rus : rus.filter(r => r.status === filter);
  const counts = {
    all: rus.length,
    green: rus.filter(r => r.status === "green").length,
    amber: rus.filter(r => r.status === "amber").length,
    red: rus.filter(r => r.status === "red").length,
  };

  const cardBorder: Record<string, string> = {
    green: "border-green-500/40 bg-green-500/5",
    amber: "border-amber-500/40 bg-amber-500/5",
    red: "border-red-500/40 bg-red-500/5",
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Traffic Light</h1>
        <p className="text-slate-400 text-sm mt-0.5">Portfolio health at a glance</p>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
          <AlertTriangle className="w-4 h-4" /> {error}
        </div>
      )}

      {/* Filter tabs */}
      <div className="flex gap-2 flex-wrap">
        {(["all", "green", "amber", "red"] as const).map(s => (
          <button
            key={s}
            onClick={() => setFilter(s)}
            className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-colors ${
              filter === s
                ? s === "all"
                  ? "bg-indigo-600 text-white"
                  : s === "green"
                  ? "bg-green-500/30 text-green-300 border border-green-500/40"
                  : s === "amber"
                  ? "bg-amber-500/30 text-amber-300 border border-amber-500/40"
                  : "bg-red-500/30 text-red-300 border border-red-500/40"
                : "bg-white/5 text-slate-400 hover:bg-white/10"
            }`}
          >
            {s === "all" ? "All" : s.charAt(0).toUpperCase() + s.slice(1)}
            <span className="ml-2 text-xs opacity-70">{counts[s]}</span>
          </button>
        ))}
      </div>

      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {Array.from({length: 8}).map((_, i) => <Skeleton key={i} className="h-44" />)}
        </div>
      ) : filtered.length === 0 ? (
        <EmptyState />
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {filtered.map(ru => {
            const hs = scores.get(ru.ru_id);
            return (
              <Link
                key={ru.ru_id}
                href={`/ru/${encodeURIComponent(ru.ru_id)}`}
                className={`rounded-xl border p-5 hover:scale-[1.02] transition-transform cursor-pointer block ${cardBorder[ru.status] || "border-white/20 bg-white/5"}`}
              >
                <div className="flex items-start justify-between mb-3">
                  <div className="flex-1 min-w-0">
                    <h3 className="text-sm font-semibold text-white truncate">{ru.name || ru.ru_id}</h3>
                    <p className="text-xs text-slate-500 mt-0.5">{ru.phase} · PM: {ru.pm || "—"}</p>
                  </div>
                  <HealthBadge status={ru.status} score={ru.health_score} />
                </div>

                <div className="grid grid-cols-2 gap-2 text-xs mt-3">
                  <div>
                    <p className="text-slate-500">Budget</p>
                    <p className="text-slate-200 font-medium">{formatCurrency(ru.total_budget)}</p>
                  </div>
                  <div>
                    <p className="text-slate-500">EAC</p>
                    <p className="text-slate-200 font-medium">{formatCurrency(ru.total_eac)}</p>
                  </div>
                  <div>
                    <p className="text-slate-500">Variance</p>
                    <p className={`font-medium ${ru.variance >= 0 ? "text-green-400" : "text-red-400"}`}>
                      {ru.variance >= 0 ? "+" : ""}{formatCurrency(ru.variance)}
                    </p>
                  </div>
                  <div>
                    <p className="text-slate-500">Headcount</p>
                    <p className="text-slate-200 font-medium">{ru.headcount}</p>
                  </div>
                </div>

                {hs && (
                  <div className="mt-3 pt-3 border-t border-white/10">
                    <div className="flex items-center justify-between text-xs">
                      <span className="text-slate-500">% Complete</span>
                      <span className="text-slate-300">{formatPercent(ru.pct_complete)}</span>
                    </div>
                    <div className="w-full h-1.5 bg-white/10 rounded-full mt-1.5 overflow-hidden">
                      <div
                        className="h-full rounded-full bg-indigo-500 transition-all"
                        style={{width: `${Math.min(100, ru.pct_complete)}%`}}
                      />
                    </div>
                  </div>
                )}
              </Link>
            );
          })}
        </div>
      )}

      {/* Summary row */}
      {!loading && rus.length > 0 && (
        <div className="glass-card p-4 flex flex-wrap gap-6">
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full bg-green-400" />
            <span className="text-sm text-slate-300">{counts.green} On Track</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full bg-amber-400" />
            <span className="text-sm text-slate-300">{counts.amber} At Risk</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full bg-red-400" />
            <span className="text-sm text-slate-300">{counts.red} Critical</span>
          </div>
          <div className="ml-auto text-xs text-slate-500">{rus.length} total RUs</div>
        </div>
      )}
    </div>
  );
}
