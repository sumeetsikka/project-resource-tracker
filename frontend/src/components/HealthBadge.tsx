export default function HealthBadge({status, score}: {status: string; score?: number}) {
  const cls =
    status === "green"
      ? "bg-green-500/20 text-green-400 border-green-500/40"
      : status === "amber"
      ? "bg-amber-500/20 text-amber-400 border-amber-500/40"
      : "bg-red-500/20 text-red-400 border-red-500/40";
  const dotCls =
    status === "green"
      ? "bg-green-400"
      : status === "amber"
      ? "bg-amber-400"
      : "bg-red-400";
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full border text-xs font-medium ${cls}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${dotCls}`} />
      {score !== undefined
        ? score.toFixed(0)
        : status.charAt(0).toUpperCase() + status.slice(1)}
    </span>
  );
}
