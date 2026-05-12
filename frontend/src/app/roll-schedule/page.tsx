"use client";
import { useEffect, useState } from "react";
import { getRollSchedule } from "@/lib/api";
import EmptyState from "@/components/EmptyState";
import { AlertTriangle, Calendar } from "lucide-react";

function Skeleton({className = ""}: {className?: string}) {
  return <div className={`animate-pulse bg-white/10 rounded-lg ${className}`} />;
}

export default function RollSchedulePage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getRollSchedule()
      .then((raw: any) => {
        if (Array.isArray(raw)) {
          const sched: Record<string, any[]> = {};
          raw.forEach((item: any) => {
            const status = (item.resources || []).map((r: any) => ({
              ...r,
              action: r.status === "Rolling Off" ? "off" : (r.status === "TBD" || r.status === "Vacancy") ? "tbd" : "on",
              type: r.status === "Rolling Off" ? "roll_off" : (r.status === "TBD" || r.status === "Vacancy") ? "tbd" : "roll_on",
            }));
            sched[item.month] = status;
          });
          setData({schedule: sched});
        } else {
          setData(raw);
        }
      })
      .catch((e: any) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const schedule: Record<string, any[]> = data?.schedule || {};
  const months = Object.keys(schedule).sort();

  const totalRollOffs = months.reduce((s, m) => s + (schedule[m]?.filter((r: any) => r.action === "off" || r.type === "roll_off").length || 0), 0);
  const totalRollOns = months.reduce((s, m) => s + (schedule[m]?.filter((r: any) => r.action === "on" || r.type === "roll_on").length || 0), 0);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Roll Schedule</h1>
        <p className="text-slate-400 text-sm mt-0.5">Resource roll-offs and roll-ons by month</p>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
          <AlertTriangle className="w-4 h-4" /> {error}
        </div>
      )}

      {!loading && months.length > 0 && (
        <div className="grid grid-cols-3 gap-4">
          <div className="glass-card p-4">
            <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Months Shown</p>
            <p className="text-2xl font-bold text-white">{months.length}</p>
          </div>
          <div className="glass-card p-4">
            <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Total Roll-offs</p>
            <p className="text-2xl font-bold text-red-400">{totalRollOffs}</p>
          </div>
          <div className="glass-card p-4">
            <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Total Roll-ons</p>
            <p className="text-2xl font-bold text-green-400">{totalRollOns}</p>
          </div>
        </div>
      )}

      {loading ? (
        <div className="space-y-4">
          {Array.from({length: 4}).map((_, i) => <Skeleton key={i} className="h-36" />)}
        </div>
      ) : months.length === 0 ? (
        <EmptyState />
      ) : (
        <div className="space-y-4">
          {months.map(month => {
            const entries: any[] = schedule[month] || [];
            const offs = entries.filter(r => r.action === "off" || r.type === "roll_off");
            const ons = entries.filter(r => r.action === "on" || r.type === "roll_on");
            const tbds = entries.filter(r => r.status === "TBD" || r.type === "tbd");
            if (entries.length === 0) return null;
            return (
              <div key={month} className="glass-card p-5">
                <div className="flex items-center gap-2 mb-4">
                  <Calendar className="w-4 h-4 text-indigo-400" />
                  <h2 className="text-base font-semibold text-white">{month}</h2>
                  <span className="text-xs text-slate-500 ml-auto">{entries.length} resource event{entries.length !== 1 ? "s" : ""}</span>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                  {[...offs, ...ons, ...tbds].map((r: any, i: number) => {
                    const isOff = r.action === "off" || r.type === "roll_off";
                    const isOn = r.action === "on" || r.type === "roll_on";
                    return (
                      <div key={i} className={`rounded-lg p-3 border ${
                        isOff ? "bg-red-500/10 border-red-500/30" : isOn ? "bg-green-500/10 border-green-500/30" : "bg-amber-500/10 border-amber-500/30"
                      }`}>
                        <div className="flex items-start justify-between">
                          <div>
                            <p className="text-sm text-white font-medium">{r.name || r.enterprise_id}</p>
                            <p className="text-xs text-slate-400 mt-0.5">{r.role} · {r.level}</p>
                            <p className="text-xs text-slate-500 mt-0.5">{r.ru_id}</p>
                          </div>
                          <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
                            isOff ? "bg-red-500/20 text-red-400" : isOn ? "bg-green-500/20 text-green-400" : "bg-amber-500/20 text-amber-400"
                          }`}>
                            {isOff ? "Rolling Off" : isOn ? "Rolling On" : "TBD"}
                          </span>
                        </div>
                        {r.end_date && <p className="text-xs text-slate-600 mt-1.5">End: {r.end_date}</p>}
                      </div>
                    );
                  })}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
