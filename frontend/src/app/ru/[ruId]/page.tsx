"use client";
import { useEffect, useState } from "react";
import { use } from "react";
import {
  getRUDetail, getRUMonthly, getRUResources, getComments, saveComment, addReply,
  formatCurrency, formatPercent, Resource
} from "@/lib/api";
import HealthBadge from "@/components/HealthBadge";
import EmptyState from "@/components/EmptyState";
import { AlertTriangle, MessageSquare, Send, ChevronDown, ChevronRight } from "lucide-react";
import { ComposedChart, Line, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Legend } from "recharts";
import Link from "next/link";

function Skeleton({className = ""}: {className?: string}) {
  return <div className={`animate-pulse bg-white/10 rounded-lg ${className}`} />;
}

export default function RUDetailPage({params}: {params: Promise<{ruId: string}>}) {
  const {ruId} = use(params);
  const decodedRuId = decodeURIComponent(ruId);

  const [detail, setDetail] = useState<any>(null);
  const [monthly, setMonthly] = useState<any>(null);
  const [resources, setResources] = useState<Resource[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Commentary
  const [selectedMonth, setSelectedMonth] = useState("");
  const [comments, setComments] = useState<any[]>([]);
  const [newComment, setNewComment] = useState("");
  const [replyText, setReplyText] = useState<Record<string, string>>({});
  const [savingComment, setSavingComment] = useState(false);
  const [commentsExpanded, setCommentsExpanded] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const [d, m, r] = await Promise.all([
          getRUDetail(decodedRuId),
          getRUMonthly(decodedRuId).catch(() => null),
          getRUResources(decodedRuId).catch(() => ({resources: []})),
        ]);
        setDetail(d);
        setMonthly(m);
        setResources(r.resources || []);
        // Set default selected month
        const months = m?.months || m?.data?.map((x: any) => x.month) || [];
        if (months.length > 0) setSelectedMonth(months[months.length - 1]);
      } catch (e: any) {
        setError(e.message);
      } finally {
        setLoading(false);
      }
    })();
  }, [decodedRuId]);

  useEffect(() => {
    if (selectedMonth) {
      getComments(decodedRuId, selectedMonth)
        .then(c => setComments(c.comments || c || []))
        .catch(() => setComments([]));
    }
  }, [selectedMonth, decodedRuId]);

  const handleAddComment = async () => {
    if (!newComment.trim()) return;
    setSavingComment(true);
    try {
      await saveComment({ru_id: decodedRuId, month: selectedMonth, text: newComment, author: "PM"});
      setNewComment("");
      const c = await getComments(decodedRuId, selectedMonth);
      setComments(c.comments || c || []);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setSavingComment(false);
    }
  };

  const handleReply = async (commentId: string) => {
    const text = replyText[commentId];
    if (!text?.trim()) return;
    try {
      await addReply({comment_id: commentId, text, author: "PM"});
      setReplyText(r => ({...r, [commentId]: ""}));
      const c = await getComments(decodedRuId, selectedMonth);
      setComments(c.comments || c || []);
    } catch (e: any) {
      setError(e.message);
    }
  };

  // Build chart data
  const chartData = (() => {
    if (!monthly) return [];
    const data = monthly.data || [];
    return data.map((d: any) => ({
      month: d.month,
      actuals: d.actuals || 0,
      baseline: d.baseline || d.budget || 0,
      eac: d.eac || 0,
      forecast: d.forecast || 0,
    }));
  })();

  const months = (monthly?.months || chartData.map((d: any) => d.month)) as string[];

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-24" />
        <div className="grid grid-cols-4 gap-4">{Array.from({length: 4}).map((_, i) => <Skeleton key={i} className="h-24" />)}</div>
        <Skeleton className="h-72" />
      </div>
    );
  }

  if (error || !detail) {
    return (
      <div className="space-y-4">
        <Link href="/" className="text-indigo-400 hover:text-indigo-300 text-sm">← Back to Dashboard</Link>
        <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
          <AlertTriangle className="w-4 h-4" /> {error || "RU not found"}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Breadcrumb */}
      <Link href="/traffic-light" className="text-indigo-400 hover:text-indigo-300 text-sm">← Traffic Light</Link>

      {/* Header */}
      <div className="glass-card p-5">
        <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
          <div>
            <div className="flex items-center gap-3 mb-1">
              <h1 className="text-xl font-bold text-white">{detail.name || decodedRuId}</h1>
              <HealthBadge status={detail.status} score={detail.health_score} />
            </div>
            <p className="text-sm text-slate-400">
              Phase: <span className="text-slate-300">{detail.phase || "—"}</span>
              {detail.pm && <> · PM: <span className="text-slate-300">{detail.pm}</span></>}
            </p>
          </div>
          <div className="text-right">
            <p className="text-xs text-slate-500">Health Score</p>
            <p className="text-3xl font-bold text-indigo-400">{(detail.health_score || 0).toFixed(0)}</p>
          </div>
        </div>
      </div>

      {/* KPI row */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div className="glass-card p-4">
          <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Budget</p>
          <p className="text-xl font-bold text-white">{formatCurrency(detail.total_budget)}</p>
        </div>
        <div className="glass-card p-4">
          <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">EAC</p>
          <p className="text-xl font-bold text-indigo-400">{formatCurrency(detail.total_eac)}</p>
        </div>
        <div className="glass-card p-4">
          <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">Variance</p>
          <p className={`text-xl font-bold ${detail.variance >= 0 ? "text-green-400" : "text-red-400"}`}>
            {detail.variance >= 0 ? "+" : ""}{formatCurrency(detail.variance)}
          </p>
        </div>
        <div className="glass-card p-4">
          <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">% Complete</p>
          <p className="text-xl font-bold text-white">{formatPercent(detail.pct_complete || 0)}</p>
          <div className="w-full h-1.5 bg-white/10 rounded-full mt-2 overflow-hidden">
            <div className="h-full bg-indigo-500 rounded-full" style={{width: `${Math.min(100, detail.pct_complete || 0)}%`}} />
          </div>
        </div>
      </div>

      {/* Monthly Chart */}
      {chartData.length > 0 && (
        <div className="glass-card p-5">
          <h2 className="text-base font-semibold text-white mb-4">Monthly Financials</h2>
          <ResponsiveContainer width="100%" height={280}>
            <ComposedChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="month" tick={{fill: "#94a3b8", fontSize: 11}} axisLine={false} tickLine={false} />
              <YAxis tick={{fill: "#94a3b8", fontSize: 11}} axisLine={false} tickLine={false} tickFormatter={v => `$${(v / 1000).toFixed(0)}K`} />
              <Tooltip
                contentStyle={{background: "#1e293b", border: "1px solid rgba(255,255,255,0.1)", borderRadius: "8px"}}
                formatter={(v: any, name: string) => [`$${(v / 1000).toFixed(1)}K`, name]}
              />
              <Legend formatter={v => <span style={{color: "#94a3b8", fontSize: "11px"}}>{v}</span>} />
              <Bar dataKey="actuals" fill="rgba(99,102,241,0.5)" name="Actuals" radius={[2, 2, 0, 0]} />
              <Line type="monotone" dataKey="baseline" stroke="#ef4444" strokeWidth={2} strokeDasharray="6 3" dot={false} name="Baseline" />
              <Line type="monotone" dataKey="eac" stroke="#22c55e" strokeWidth={2} dot={false} name="EAC" />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Resources Table */}
      <div className="glass-card p-5">
        <h2 className="text-base font-semibold text-white mb-4">Resources ({resources.length})</h2>
        {resources.length === 0 ? (
          <EmptyState message="No resources found for this RU" />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-white/10">
                  <th className="text-left py-2 pr-3 text-xs text-slate-500 font-medium">Name</th>
                  <th className="text-left py-2 px-3 text-xs text-slate-500 font-medium">Role</th>
                  <th className="text-left py-2 px-3 text-xs text-slate-500 font-medium">Level</th>
                  <th className="text-left py-2 px-3 text-xs text-slate-500 font-medium">Country</th>
                  <th className="text-right py-2 px-3 text-xs text-slate-500 font-medium">LCR</th>
                  <th className="text-left py-2 px-3 text-xs text-slate-500 font-medium">Status</th>
                  <th className="text-left py-2 pl-3 text-xs text-slate-500 font-medium">End</th>
                </tr>
              </thead>
              <tbody>
                {resources.map(r => (
                  <tr key={r.enterprise_id} className="border-b border-white/5 hover:bg-white/5">
                    <td className="py-2 pr-3">
                      <span className="text-white text-xs font-medium">{r.name}</span>
                      {r.is_subcontractor && (
                        <span className="ml-1.5 text-xs bg-purple-500/20 text-purple-400 px-1.5 py-0.5 rounded-full">SC</span>
                      )}
                    </td>
                    <td className="py-2 px-3 text-slate-400 text-xs">{r.role}</td>
                    <td className="py-2 px-3">
                      <span className="text-xs bg-indigo-500/20 text-indigo-400 px-1.5 py-0.5 rounded-full">{r.level}</span>
                    </td>
                    <td className="py-2 px-3 text-slate-400 text-xs">{r.country}</td>
                    <td className="py-2 px-3 text-right text-slate-300 text-xs">${r.lcr?.toFixed(0)}</td>
                    <td className="py-2 px-3">
                      <span className={`text-xs px-1.5 py-0.5 rounded-full ${
                        r.status === "Active" || r.status === "active" ? "bg-green-500/20 text-green-400" : "bg-amber-500/20 text-amber-400"
                      }`}>{r.status}</span>
                    </td>
                    <td className="py-2 pl-3 text-slate-500 text-xs">{r.end_date}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Commentary */}
      <div className="glass-card p-5">
        <button
          onClick={() => setCommentsExpanded(e => !e)}
          className="flex items-center justify-between w-full mb-3"
        >
          <div className="flex items-center gap-2">
            <MessageSquare className="w-4 h-4 text-indigo-400" />
            <h2 className="text-base font-semibold text-white">Commentary</h2>
          </div>
          {commentsExpanded ? <ChevronDown className="w-4 h-4 text-slate-400" /> : <ChevronRight className="w-4 h-4 text-slate-400" />}
        </button>

        {commentsExpanded && (
          <div className="space-y-4">
            {/* Month selector */}
            <div className="flex items-center gap-3">
              <label className="text-xs text-slate-400">Month:</label>
              <select
                value={selectedMonth}
                onChange={e => setSelectedMonth(e.target.value)}
                className="bg-white/5 border border-white/10 rounded-lg px-3 py-1.5 text-sm text-white outline-none"
              >
                {months.length > 0
                  ? months.map(m => <option key={m} value={m}>{m}</option>)
                  : <option value="">No months available</option>
                }
              </select>
            </div>

            {/* Comment thread */}
            {comments.length === 0 ? (
              <p className="text-slate-600 text-sm italic">No comments for this month. Add the first one below.</p>
            ) : (
              <div className="space-y-3">
                {comments.map((c: any, i: number) => (
                  <div key={c.id || i} className="bg-white/5 rounded-lg p-3">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="w-5 h-5 rounded-full bg-indigo-600 flex items-center justify-center text-xs text-white font-bold">
                        {(c.author || "?").charAt(0)}
                      </span>
                      <span className="text-xs font-medium text-slate-300">{c.author || "PM"}</span>
                      <span className="text-xs text-slate-600 ml-auto">{c.timestamp || c.created_at || ""}</span>
                    </div>
                    <p className="text-sm text-slate-300 ml-7">{c.text}</p>
                    {/* Replies */}
                    {c.replies?.length > 0 && (
                      <div className="ml-7 mt-2 space-y-2 border-l border-white/10 pl-3">
                        {c.replies.map((r: any, j: number) => (
                          <div key={j}>
                            <div className="flex items-center gap-1.5 mb-0.5">
                              <span className="text-xs text-slate-400 font-medium">{r.author}</span>
                              <span className="text-xs text-slate-600">{r.timestamp || ""}</span>
                            </div>
                            <p className="text-xs text-slate-400">{r.text}</p>
                          </div>
                        ))}
                      </div>
                    )}
                    {/* Reply input */}
                    <div className="flex gap-2 mt-2 ml-7">
                      <input
                        value={replyText[c.id || i] || ""}
                        onChange={e => setReplyText(r => ({...r, [c.id || i]: e.target.value}))}
                        onKeyDown={e => e.key === "Enter" && handleReply(c.id || String(i))}
                        placeholder="Reply..."
                        className="flex-1 bg-white/5 border border-white/10 rounded px-2 py-1 text-xs text-white outline-none"
                      />
                      <button
                        onClick={() => handleReply(c.id || String(i))}
                        className="text-xs text-indigo-400 hover:text-indigo-300 px-2"
                      >
                        Reply
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}

            {/* New comment */}
            <div className="flex gap-2">
              <input
                value={newComment}
                onChange={e => setNewComment(e.target.value)}
                onKeyDown={e => e.key === "Enter" && !e.shiftKey && handleAddComment()}
                placeholder={`Add a comment for ${selectedMonth}...`}
                className="flex-1 bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white outline-none focus:border-indigo-500/50 placeholder-slate-600"
              />
              <button
                onClick={handleAddComment}
                disabled={savingComment || !newComment.trim()}
                className="flex items-center gap-1.5 px-4 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-lg text-sm font-medium transition-colors"
              >
                <Send className="w-3.5 h-3.5" />
                {savingComment ? "..." : "Post"}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
