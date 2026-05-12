interface KPICardProps {
  label: string;
  value: string;
  sub?: string;
  trend?: "up" | "down" | "neutral";
  color?: "green" | "red" | "amber" | "blue" | "default";
}
export default function KPICard({label, value, sub, trend, color = "default"}: KPICardProps) {
  const colorMap: Record<string, string> = {
    green: "text-green-400",
    red: "text-red-400",
    amber: "text-amber-400",
    blue: "text-indigo-400",
    default: "text-white",
  };
  const trendIcon = trend === "up" ? "↑" : trend === "down" ? "↓" : "";
  const trendColor = trend === "up" ? "text-green-400" : trend === "down" ? "text-red-400" : "";
  return (
    <div className="glass-card p-5">
      <p className="text-xs text-slate-400 uppercase tracking-wider mb-1">{label}</p>
      <p className={`text-2xl font-bold ${colorMap[color]}`}>
        {value}
        {trendIcon && <span className={`text-sm ml-1 ${trendColor}`}>{trendIcon}</span>}
      </p>
      {sub && <p className="text-xs text-slate-500 mt-1">{sub}</p>}
    </div>
  );
}
