"use client";
import { useEffect, useState, useRef } from "react";
import {
  getSummary, getRUList, getRollSchedule, getHealthScores,
  regenerateSample, formatCurrency, formatPercent,
  uploadFile, KPISummary, RUSummary, HealthScore
} from "@/lib/api";
import KPICard from "@/components/KPICard";
import HealthBadge from "@/components/HealthBadge";
import EmptyState from "@/components/EmptyState";
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer, Legend } from "recharts";
import { Upload, RefreshCw, ChevronDown, AlertTriangle } from "lucide-react";
import Link from "next/link";

const COLORS = ["#6366f1", "#22c55e", "#f59e0b", "#ef4444", "#06b6d4", "#8b5cf6"];

function Skeleton({className = ""}: {className?: string}) {
  return <div className={`animate-pulse bg-white/10 rounded-lg ${className}`} />;
}

export default function DashboardPage() {
  const [summary, setSummary] = useState<KPISummary | null>(null);
  const [rus, setRus] = useState<RUSummary[]>([]);
  const [rollSchedule, setRollSchedule] = useState<any>(null);
  const [healthScores, setHealthScores] = useState<HealthScore[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [regenerating, setRegenerating] = useState(false);
  const [showRegenMenu, setShowRegenMenu] = useState(false);
  const [uploading, setUploading] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  const fetchAll = async () => {
    setLoading(true);
    setError(null);
    try {
      const [s, r, rs, hs] = await Promise.all([
        getSummary(),
        getRUList(),
        getRollSchedule().catch(() => null),
        getHealthScores().catch(() => ({scores: []})),
      ]);
      setSummary(s);
      setRus(r.rus || []);
      setRollSchedule(rs);
      setHealthScores(hs.scores || []);
    } catch (e: any) {
      setError(e.message || "Failed to load data");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAll();
  }, []);

  useEffect(() => {
    const handler = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setShowRegenMenu(false);
      }
    };
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, []);

  const handleRegen = async (rus: number) => {
    setRegenerating(true);
    setShowRegenMenu(false);
    try {
      await regenerateSample(rus);
      await fetchAll();
    } catch (e: any) {
      setError(e.message);
    } finally {
      setRegenerating(false);
    }
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      await uploadFile(file);
      await fetchAll();
    } catch (e: any) {
      setError(e.message);
    } finally {
      setUploading(false);
    }
  };

  // Build cost-by-RU donut data
  const pieData = rus.slice(0, 6).map((r, i) => ({
    name: r.name || r.ru_id,
    value: Math.round(r.total_eac / 1000),
  }));

  // Top movers: biggest variance magnitude
  const topMovers = [...rus]
    .sort((a, b) => Math.abs(b.variance) - Math.abs(a.variance))
    .slice(0, 5);

  // Upcoming roll-offs from roll schedule
  const rollOffs: any[] = [];
  if (rollSchedule?.schedule) {
    for (const month of Object.keys(rollSchedule.schedule).sort().slice(0, 3)) {
      const items = rollSchedule.schedule[month] || [];
      items.forEach((r: any) => rollOffs.push({...r, month}));
    }
  }

  const budgetPct = summary
    ? Math.min(100, (summary.spent_to_date / summary.total_budget) * 100)
    : 0;
  const budgetColor =
    budgetPct > 90 ? "bg-red-500" : budgetPct > 75 ? "bg-amber-500" : "bg-indigo-500";

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white">Project Resource & Forecast Tracker</h1>
          <p className="text-slate-400 text-sm mt-0.5">
            {summary?.project_name || "ATO EOTE"} · {summary?.contract_label || ""} · {summary?.current_month || ""}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <input ref={fileRef} type="file" accept=".xlsx,.xls" className="hidden" onChange={handleUpload} />
          <button
            onClick={() => fileRef.current?.click()}
            disabled={uploading}
            className="flex items-center gap-2 px-3 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-medium transition-colors disabled:opacity-50"
          >
            <Upload className="w-4 h-4" />
            {uploading ? "Uploading..." : "Upload Workbook"}
          </button>
          <div className="relative" ref={menuRef}>
            <button
              onClick={() => setShowRegenMenu(o => !o)}
              disabled={regenerating}
              className="flex items-center gap-1 px-3 py-2 rounded-lg bg-white/10 hover:bg-white/20 text-slate-300 text-sm transition-colors disabled:opacity-50"
            >
              <RefreshCw className={`w-4 h-4 ${regenerating ? "animate-spin" : ""}`} />
              Sample
              <ChevronDown className="w-3 h-3" />
            </button>
            {showRegenMenu && (
              <div className="absolute right-0 mt-1 w-44 bg-slate-800 border border-white/10 rounded-lg shadow-xl z-10 overflow-hidden">
                {[3, 5, 8, 12].map(n => (
                  <button
                    key={n}
                    onClick={() => handleRegen(n)}
                    className="w-full text-left px-4 py-2 text-sm text-slate-300 hover:bg-white/10 transition-colors"
                  >
                    Regenerate {n} RUs
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
          <AlertTriangle className="w-4 h-4 flex-shrink-0" />
          {error}
          <button onClick={fetchAll} className="ml-auto underline hover:no-underline">Retry</button>
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {loading ? (
          Array.from({length: 4}).map((_, i) => <Skeleton key={i} className="h-28" />)
        ) : summary ? (
          <>
            <KPICard
              label="Total Budget"
              value={formatCurrency(summary.total_budget)}
              sub={summary.contract_label}
              color="blue"
            />
            <KPICard
              label="Spent to Date"
              value={formatCurrency(summary.spent_to_date)}
              sub={`${formatPercent(budgetPct)} consumed`}
              color={budgetPct > 90 ? "red" : budgetPct > 75 ? "amber" : "default"}
            />
            <KPICard
              label="Variance (Budget − EAC)"
              value={formatCurrency(summary.variance)}
              sub={`EAC: ${formatCurrency(summary.total_eac)}`}
              color={summary.variance >= 0 ? "green" : "red"}
              trend={summary.variance >= 0 ? "up" : "down"}
            />
            <KPICard
              label="Headcount"
              value={summary.headcount.toString()}
              sub={`Health: ${summary.health_score?.toFixed(0) ?? "—"}`}
              color="default"
            />
          </>
        ) : (
          <div className="col-span-4"><EmptyState /></div>
        )}
      </div>

      {/* Budget Consumption Bar */}
      {summary && (
        <div className="glass-card p-5">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm text-slate-400">Budget Consumption</span>
            <span className="text-sm font-medium text-white">{formatPercent(budgetPct)}</span>
          </div>
          <div className="w-full h-3 bg-white/10 rounded-full overflow-hidden">
            <div
              className={`h-full rounded-full transition-all duration-700 ${budgetColor}`}
              style={{width: `${budgetPct}%`}}
            />
          </div>
          <div className="flex justify-between mt-1.5 text-xs text-slate-500">
            <span>{formatCurrency(summary.spent_to_date)} spent</span>
            <span>{formatCurrency(summary.total_budget - summary.spent_to_date)} remaining</span>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* RU Performance Matrix */}
        <div className="lg:col-span-2 glass-card p-5">
          <h2 className="text-base font-semibold text-white mb-4">RU Performance Matrix</h2>
          {loading ? (
            <div className="space-y-2">
              {Array.from({length: 5}).map((_, i) => <Skeleton key={i} className="h-10" />)}
            </div>
          ) : rus.length === 0 ? (
            <EmptyState message="No RUs loaded" />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-white/10">
                    <th className="text-left py-2 pr-3 text-xs text-slate-500 font-medium">RU</th>
                    <th className="text-right py-2 px-2 text-xs text-slate-500 font-medium">Budget</th>
                    <th className="text-right py-2 px-2 text-xs text-slate-500 font-medium">EAC</th>
                    <th className="text-right py-2 px-2 text-xs text-slate-500 font-medium">Variance</th>
                    <th className="text-right py-2 px-2 text-xs text-slate-500 font-medium">HC</th>
                    <th className="text-right py-2 pl-2 text-xs text-slate-500 font-medium">Health</th>
                  </tr>
                </thead>
                <tbody>
                  {rus.map(ru => {
                    const rowBg =
                      ru.status === "red"
                        ? "border-l-2 border-l-red-500/50"
                        : ru.status === "amber"
                        ? "border-l-2 border-l-amber-500/50"
                        : "border-l-2 border-l-green-500/50";
                    return (
                      <tr
                        key={ru.ru_id}
                        className={`border-b border-white/5 hover:bg-white/5 transition-colors ${rowBg}`}
                      >
                        <td className="py-2.5 pr-3">
                          <Link href={`/ru/${encodeURIComponent(ru.ru_id)}`} className="text-indigo-400 hover:text-indigo-300 font-medium">
                            {ru.name || ru.ru_id}
                          </Link>
                          {ru.phase && <span className="ml-2 text-xs text-slate-500">{ru.phase}</span>}
                        </td>
                        <td className="text-right py-2.5 px-2 text-slate-300">{formatCurrency(ru.total_budget)}</td>
                        <td className="text-right py-2.5 px-2 text-slate-300">{formatCurrency(ru.total_eac)}</td>
                        <td className={`text-right py-2.5 px-2 font-medium ${ru.variance >= 0 ? "text-green-400" : "text-red-400"}`}>
                          {ru.variance >= 0 ? "+" : ""}{formatCurrency(ru.variance)}
                        </td>
                        <td className="text-right py-2.5 px-2 text-slate-400">{ru.headcount}</td>
                        <td className="text-right py-2.5 pl-2">
                          <HealthBadge status={ru.status} score={ru.health_score} />
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Cost by RU Donut */}
        <div className="glass-card p-5">
          <h2 className="text-base font-semibold text-white mb-4">EAC by RU</h2>
          {loading ? (
            <Skeleton className="h-52" />
          ) : pieData.length === 0 ? (
            <EmptyState message="No data" />
          ) : (
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie
                  data={pieData}
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={85}
                  paddingAngle={2}
                  dataKey="value"
                >
                  {pieData.map((_, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{background: "#1e293b", border: "1px solid rgba(255,255,255,0.1)", borderRadius: "8px"}}
                  labelStyle={{color: "#94a3b8"}}
                  formatter={(v: any) => [`$${v}K`, "EAC"]}
                />
                <Legend
                  iconSize={8}
                  iconType="circle"
                  formatter={(value) => <span style={{color: "#94a3b8", fontSize: "11px"}}>{value}</span>}
                />
              </PieChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Top Movers */}
        <div className="glass-card p-5">
          <h2 className="text-base font-semibold text-white mb-4">Top Movers (by Variance)</h2>
          {loading ? (
            <div className="space-y-2">{Array.from({length: 5}).map((_, i) => <Skeleton key={i} className="h-10" />)}</div>
          ) : topMovers.length === 0 ? (
            <EmptyState message="No data" />
          ) : (
            <div className="space-y-2">
              {topMovers.map(ru => {
                const maxVar = Math.abs(topMovers[0].variance) || 1;
                const barW = (Math.abs(ru.variance) / maxVar) * 100;
                return (
                  <div key={ru.ru_id} className="flex items-center gap-3">
                    <div className="w-32 text-xs text-slate-400 truncate">{ru.name || ru.ru_id}</div>
                    <div className="flex-1 h-6 bg-white/5 rounded overflow-hidden relative">
                      <div
                        className={`h-full rounded transition-all ${ru.variance >= 0 ? "bg-green-500/40" : "bg-red-500/40"}`}
                        style={{width: `${barW}%`}}
                      />
                      <span className={`absolute inset-0 flex items-center px-2 text-xs font-medium ${ru.variance >= 0 ? "text-green-400" : "text-red-400"}`}>
                        {ru.variance >= 0 ? "+" : ""}{formatCurrency(ru.variance)}
                      </span>
                    </div>
                    <HealthBadge status={ru.status} />
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Upcoming Roll-offs */}
        <div className="glass-card p-5">
          <h2 className="text-base font-semibold text-white mb-4">Upcoming Roll-offs / Roll-ons</h2>
          {loading ? (
            <div className="space-y-2">{Array.from({length: 5}).map((_, i) => <Skeleton key={i} className="h-10" />)}</div>
          ) : rollOffs.length === 0 ? (
            <EmptyState message="No upcoming roll-offs" />
          ) : (
            <div className="space-y-2">
              {rollOffs.slice(0, 8).map((r, i) => (
                <div key={i} className="flex items-center justify-between py-2 border-b border-white/5">
                  <div>
                    <p className="text-sm text-white font-medium">{r.name || r.enterprise_id}</p>
                    <p className="text-xs text-slate-500">{r.role} · {r.ru_id}</p>
                  </div>
                  <div className="text-right">
                    <p className="text-xs text-slate-400">{r.month}</p>
                    <span className={`text-xs px-2 py-0.5 rounded-full ${r.type === "roll_off" || r.action === "off" ? "bg-red-500/20 text-red-400" : "bg-green-500/20 text-green-400"}`}>
                      {r.type === "roll_off" || r.action === "off" ? "Rolling Off" : "Rolling On"}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Health Legend */}
      <div className="glass-card p-4">
        <div className="flex flex-wrap items-center gap-6">
          <span className="text-xs text-slate-500 uppercase tracking-wider font-semibold">Health Legend</span>
          <div className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-green-400" />
            <span className="text-xs text-slate-400">Green (80–100): On track</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-amber-400" />
            <span className="text-xs text-slate-400">Amber (50–79): Monitor closely</span>
          </div>
          <div className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-red-400" />
            <span className="text-xs text-slate-400">Red (0–49): At risk</span>
          </div>
          <div className="ml-auto text-xs text-slate-600">
            {summary?.active_workbook ? `Workbook: ${summary.active_workbook}` : "No workbook loaded"}
          </div>
        </div>
      </div>
    </div>
  );
}
