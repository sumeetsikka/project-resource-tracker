"use client";
import { useEffect, useState } from "react";
import { getOrgChart } from "@/lib/api";
import EmptyState from "@/components/EmptyState";
import { AlertTriangle, ChevronDown, ChevronRight } from "lucide-react";

function OrgNode({node, depth = 0}: {node: any; depth?: number}) {
  const [expanded, setExpanded] = useState(depth < 2);
  const children: any[] = node.children || node.reports || [];

  return (
    <div className={`${depth > 0 ? "ml-6 border-l border-white/10 pl-4" : ""}`}>
      <div
        className={`flex items-center gap-2 py-2 px-3 rounded-lg mb-1 cursor-pointer transition-colors ${
          depth === 0 ? "bg-indigo-600/20 border border-indigo-500/30" :
          depth === 1 ? "bg-white/5 hover:bg-white/10" : "hover:bg-white/5"
        }`}
        onClick={() => children.length > 0 && setExpanded(e => !e)}
      >
        {children.length > 0 ? (
          expanded
            ? <ChevronDown className="w-3.5 h-3.5 text-slate-400 flex-shrink-0" />
            : <ChevronRight className="w-3.5 h-3.5 text-slate-400 flex-shrink-0" />
        ) : (
          <span className="w-3.5 h-3.5 flex-shrink-0" />
        )}
        <div className="flex items-center gap-2.5 flex-1 min-w-0">
          <div className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold flex-shrink-0 ${
            depth === 0 ? "bg-indigo-600 text-white" :
            depth === 1 ? "bg-indigo-500/30 text-indigo-300" : "bg-white/10 text-slate-400"
          }`}>
            {(node.name || "?").charAt(0)}
          </div>
          <div className="min-w-0">
            <p className="text-sm font-medium text-white truncate">{node.name || node.title}</p>
            <p className="text-xs text-slate-500 truncate">{node.role || node.position || node.level}</p>
          </div>
          {node.ru_id && (
            <span className="ml-auto text-xs bg-white/5 border border-white/10 px-2 py-0.5 rounded-full text-slate-500">
              {node.ru_id}
            </span>
          )}
          {children.length > 0 && (
            <span className="text-xs text-slate-600 flex-shrink-0 ml-2">{children.length}</span>
          )}
        </div>
      </div>
      {expanded && children.length > 0 && (
        <div>
          {children.map((child: any, i: number) => (
            <OrgNode key={i} node={child} depth={depth + 1} />
          ))}
        </div>
      )}
    </div>
  );
}

export default function OrgPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getOrgChart()
      .then(setData)
      .catch((e: any) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  // API returns {peers: [...], seconded: [...]}; also support {chart} or {root} or raw root.
  const peers: any[] = data?.peers || (Array.isArray(data) ? data : (data?.chart?.children || data?.root?.children || []));
  const seconded: any[] = data?.seconded || [];
  const root = data?.chart || data?.root || (peers.length ? null : data);
  const hasData = peers.length > 0 || (root && (root.name || root.title || Array.isArray(root)));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Org Chart</h1>
        <p className="text-slate-400 text-sm mt-0.5">Project organizational hierarchy. Click to expand/collapse.</p>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-sm">
          <AlertTriangle className="w-4 h-4" /> {error}
        </div>
      )}

      {loading ? (
        <div className="glass-card p-5 space-y-2">
          {Array.from({length: 8}).map((_, i) => (
            <div key={i} className="animate-pulse bg-white/10 rounded-lg h-10" style={{marginLeft: `${(i % 3) * 24}px`}} />
          ))}
        </div>
      ) : !hasData ? (
        <EmptyState />
      ) : (
        <div className="space-y-6">
          <div className="glass-card p-5">
            <h2 className="text-sm font-semibold text-white mb-3">Peers</h2>
            {peers.length > 0 ? (
              peers.map((node: any, i: number) => <OrgNode key={i} node={node} />)
            ) : Array.isArray(root) ? (
              root.map((node: any, i: number) => <OrgNode key={i} node={node} />)
            ) : (
              root && <OrgNode node={root} />
            )}
          </div>
          {seconded.length > 0 && (
            <div className="glass-card p-5">
              <h2 className="text-sm font-semibold text-white mb-1">Seconded Team</h2>
              <p className="text-xs text-slate-500 mb-3">Dotted-line / matrixed members supporting this program</p>
              {seconded.map((node: any, i: number) => <OrgNode key={i} node={node} />)}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
