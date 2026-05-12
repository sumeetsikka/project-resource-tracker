"use client";
import { useEffect, useState } from "react";
import { getOptimizeAllocation, formatCurrency } from "@/lib/api";
import EmptyState from "@/components/EmptyState";
import { AlertTriangle, Zap, ArrowRight } from "lucide-react";

function Skeleton({className = ""}: {className?: string}) {
  return <div className={`animate-pulse bg-white/10 rounded-lg ${className}`} />;
}

export default function OptimizerPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getOptimizeAllocation()
      .then(setData)
      .catch((e: any) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  // Filter out any subcontractor roll-off recommendations
  const recommendations: any[] = (Array.isArray(data) ? data : (data?.recommendations || [])).filter(
    (r: any) => !(r.is_subcontractor && (r.action === "remove" || r.action === "roll_off" || r.type === "roll_off"))
  );

  const totalSavings = recommendations.reduce((s: number, r: any) => s + (r.savings || r.impact || 0), 0);
  const highPriority = recommendations.filter((r: any) => r.priority === "high" || r.urgency === "high").length;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Resource Optimizer</h1>
        <p className="text-slate-400 text-sm mt-0.5">AI-driven reallocation recommendations to improve portfolio health</p>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
          <AlertTriangle className="w-4 h-4" /> {error}
        </div>
      )}

      {!loading && recommendations.length > 0 && (
        <div className="grid grid-cols-3 gap-4">
          <div className="glass-card p-4">
            <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Recommendations</p>
            <p className="text-2xl font-bold text-indigo-400">{recommendations.length}</p>
          </div>
          <div className="glass-card p-4">
            <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">High Priority</p>
            <p className="text-2xl font-bold text-amber-400">{highPriority}</p>
          </div>
          <div className="glass-card p-4">
            <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Potential Savings</p>
            <p className="text-2xl font-bold text-green-400">{formatCurrency(totalSavings)}</p>
          </div>
        </div>
      )}

      {loading ? (
        <div className="space-y-3">
          {Array.from({length: 5}).map((_, i) => <Skeleton key={i} className="h-24" />)}
        </div>
      ) : recommendations.length === 0 ? (
        <div className="flex flex-col items-center justify-center py-20">
          <div className="w-16 h-16 rounded-full bg-green-500/10 flex items-center justify-center mb-4">
            <Zap className="w-8 h-8 text-green-400" />
          </div>
          <p className="text-slate-400">No optimization recommendations at this time</p>
          <p className="text-slate-600 text-sm mt-1">Portfolio allocation looks healthy</p>
        </div>
      ) : (
        <div className="space-y-3">
          {recommendations.map((rec: any, i: number) => {
            const priorityColor =
              rec.priority === "high" || rec.urgency === "high"
                ? "border-amber-500/40 bg-amber-500/5"
                : rec.priority === "low"
                ? "border-white/10 bg-white/5"
                : "border-indigo-500/30 bg-indigo-500/5";

            return (
              <div key={i} className={`rounded-xl border p-5 ${priorityColor}`}>
                <div className="flex items-start gap-4">
                  <div className="w-9 h-9 rounded-lg bg-indigo-600/30 flex items-center justify-center flex-shrink-0">
                    <Zap className="w-4 h-4 text-indigo-400" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <h3 className="text-sm font-semibold text-white">
                        {rec.action_label || rec.title || rec.action || "Reallocation"}
                      </h3>
                      {(rec.priority || rec.urgency) && (
                        <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                          rec.priority === "high" || rec.urgency === "high"
                            ? "bg-amber-500/20 text-amber-400"
                            : "bg-indigo-500/20 text-indigo-400"
                        }`}>
                          {rec.priority || rec.urgency}
                        </span>
                      )}
                    </div>
                    <p className="text-sm text-slate-400">{rec.description || rec.rationale}</p>

                    {rec.from_ru && rec.to_ru && (
                      <div className="flex items-center gap-2 mt-2">
                        <span className="text-xs bg-red-500/10 text-red-400 px-2 py-1 rounded">{rec.from_ru}</span>
                        <ArrowRight className="w-3 h-3 text-slate-500" />
                        <span className="text-xs bg-green-500/10 text-green-400 px-2 py-1 rounded">{rec.to_ru}</span>
                        {rec.resource_name && (
                          <span className="text-xs text-slate-500">{rec.resource_name}</span>
                        )}
                      </div>
                    )}
                  </div>
                  <div className="text-right flex-shrink-0">
                    {rec.savings !== undefined && (
                      <p className="text-sm font-bold text-green-400">{formatCurrency(rec.savings)}</p>
                    )}
                    {rec.impact !== undefined && rec.savings === undefined && (
                      <p className={`text-sm font-bold ${rec.impact > 0 ? "text-green-400" : "text-red-400"}`}>
                        {formatCurrency(rec.impact)}
                      </p>
                    )}
                    <p className="text-xs text-slate-500 mt-0.5">impact</p>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      <div className="glass-card p-4">
        <p className="text-xs text-slate-500">
          Note: Subcontractor resources are excluded from all roll-off and removal recommendations.
          All subcontractors are critical project resources.
        </p>
      </div>
    </div>
  );
}
