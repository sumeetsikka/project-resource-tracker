"use client";
import { useEffect, useState } from "react";
import { getTimelineGantt } from "@/lib/api";
import EmptyState from "@/components/EmptyState";
import { AlertTriangle } from "lucide-react";

const LEVEL_COLORS: Record<string, string> = {
  Analyst: "#6366f1",
  Consultant: "#22c55e",
  "Senior Consultant": "#f59e0b",
  Manager: "#ef4444",
  "Senior Manager": "#06b6d4",
  "Associate Director": "#8b5cf6",
  Director: "#ec4899",
};

function colorForLevel(level: string) {
  return LEVEL_COLORS[level] || "#94a3b8";
}

function Skeleton({className = ""}: {className?: string}) {
  return <div className={`animate-pulse bg-white/10 rounded ${className}`} />;
}

export default function TimelinePage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getTimelineGantt()
      .then(setData)
      .catch((e: any) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const resources: any[] = Array.isArray(data) ? data : (data?.resources || []);
  // Build months from min(start) to max(end) across all resources
  const months: string[] = (() => {
    if (data?.months && data.months.length) return data.months;
    if (!resources.length) return [];
    const all = new Set<string>();
    resources.forEach(r => {
      const s = (r.start || r.start_date || "").slice(0, 7);
      const e = (r.end || r.end_date || "").slice(0, 7);
      if (s) all.add(s);
      if (e) all.add(e);
    });
    const sorted = [...all].sort();
    if (sorted.length < 2) return sorted;
    const out: string[] = [];
    let [y, m] = sorted[0].split("-").map(Number);
    const [ey, em] = sorted[sorted.length - 1].split("-").map(Number);
    while (y < ey || (y === ey && m <= em)) {
      out.push(`${y}-${String(m).padStart(2, "0")}`);
      m++; if (m > 12) { m = 1; y++; }
    }
    return out;
  })();
  const startMonth = months[0];
  const endMonth = months[months.length - 1];

  const monthIndex = (dateStr: string): number => {
    if (!dateStr || months.length === 0) return 0;
    const target = dateStr.slice(0, 7);
    const idx = months.findIndex(m => m >= target);
    return idx === -1 ? months.length : idx;
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Resource Timeline</h1>
        <p className="text-slate-400 text-sm mt-0.5">Gantt view of resource start and end dates</p>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
          <AlertTriangle className="w-4 h-4" /> {error}
        </div>
      )}

      {/* Legend */}
      <div className="glass-card p-4 flex flex-wrap gap-4">
        {Object.entries(LEVEL_COLORS).map(([level, color]) => (
          <div key={level} className="flex items-center gap-1.5">
            <span className="w-3 h-3 rounded-sm flex-shrink-0" style={{background: color}} />
            <span className="text-xs text-slate-400">{level}</span>
          </div>
        ))}
      </div>

      {loading ? (
        <div className="glass-card p-5 space-y-2">
          {Array.from({length: 10}).map((_, i) => <Skeleton key={i} className="h-8" />)}
        </div>
      ) : resources.length === 0 ? (
        <EmptyState />
      ) : (
        <div className="glass-card overflow-hidden">
          <div className="overflow-x-auto">
            <div style={{minWidth: `${Math.max(900, months.length * 60 + 250)}px`}}>
              {/* Month header */}
              <div className="flex border-b border-white/10 sticky top-0 bg-slate-900/95 backdrop-blur-sm z-10">
                <div className="w-52 flex-shrink-0 px-4 py-2 text-xs text-slate-500 font-semibold uppercase tracking-wider border-r border-white/5">
                  Resource
                </div>
                <div className="flex-1 flex">
                  {months.map(m => (
                    <div key={m} className="flex-1 text-center py-2 text-xs text-slate-600 font-medium border-r border-white/5 min-w-12">
                      {m.slice(2)} {/* Shorten to YY-MM */}
                    </div>
                  ))}
                </div>
              </div>

              {/* Resource rows */}
              {resources.map((r: any, i: number) => {
                const color = colorForLevel(r.level);
                const startStr = r.start || r.start_date || "";
                const endStr = r.end || r.end_date || "";
                const startIdx = monthIndex(startStr);
                const endIdx = monthIndex(endStr);
                const width = Math.max(1, endIdx - startIdx);

                return (
                  <div
                    key={`${r.enterprise_id}-${i}`}
                    className="flex items-center border-b border-white/5 hover:bg-white/5 group"
                    style={{height: "36px"}}
                  >
                    <div className="w-52 flex-shrink-0 px-4 border-r border-white/5 overflow-hidden">
                      <p className="text-xs text-slate-300 truncate font-medium">{r.name}</p>
                      <p className="text-xs text-slate-600 truncate">{r.level}</p>
                    </div>
                    <div className="flex-1 relative h-full flex items-center px-0">
                      {/* Grid lines */}
                      <div className="absolute inset-0 flex">
                        {months.map((m, idx) => (
                          <div key={m} className="flex-1 border-r border-white/5 min-w-12" />
                        ))}
                      </div>
                      {/* Bar */}
                      {endIdx > startIdx && (
                        <div
                          className="absolute h-5 rounded-sm opacity-80 group-hover:opacity-100 transition-opacity"
                          style={{
                            left: `${(startIdx / months.length) * 100}%`,
                            width: `${(width / months.length) * 100}%`,
                            background: color,
                          }}
                          title={`${r.name}: ${startStr} → ${endStr}`}
                        />
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
