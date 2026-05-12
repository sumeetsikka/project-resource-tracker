"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState, useEffect } from "react";
import {
  Sun, Moon, ChevronDown, ChevronRight, LayoutDashboard,
  BarChart3, Users, GitBranch, Calculator, TrendingUp,
  Calendar, Layers, UserX, Grid, Clock, GitCompare,
  Target, CreditCard, ArrowRightLeft, Network, Building2,
  Zap, Upload, Activity
} from "lucide-react";

const TOP_NAV = [
  {href: "/", label: "Dashboard", icon: LayoutDashboard, key: "1"},
  {href: "/traffic-light", label: "Traffic Light", icon: Activity, key: "2"},
  {href: "/fy-rollup", label: "FY Rollup", icon: BarChart3, key: "3"},
  {href: "/resources", label: "Resources", icon: Users, key: "4"},
  {href: "/scenarios", label: "Scenarios", icon: GitBranch, key: "5"},
  {href: "/cost-calculator", label: "Cost Calculator", icon: Calculator, key: "6"},
  {href: "/forecast-input", label: "Forecast Input", icon: TrendingUp, key: "7"},
];

const WORKFORCE_NAV = [
  {href: "/roll-schedule", label: "Roll Schedule", icon: Calendar},
  {href: "/role-gaps", label: "Workforce Mix", icon: Layers},
  {href: "/vacancies", label: "Vacancies", icon: UserX},
  {href: "/resource-matrix", label: "Resource Matrix", icon: Grid},
  {href: "/timeline", label: "Timeline", icon: Clock},
];

const ANALYSIS_NAV = [
  {href: "/period-comparison", label: "Period Compare", icon: GitCompare},
  {href: "/forecast-accuracy", label: "Forecast Accuracy", icon: Target},
  {href: "/rate-card", label: "Rate Card Deviation", icon: CreditCard},
  {href: "/compare", label: "RU Compare", icon: ArrowRightLeft},
  {href: "/variance-analysis", label: "Variance Analysis", icon: BarChart3},
  {href: "/dependencies", label: "Dependencies", icon: Network},
  {href: "/org", label: "Org Chart", icon: Building2},
];

const TOOLS_NAV = [
  {href: "/optimizer", label: "Optimizer", icon: Zap},
  {href: "/bulk-forecast", label: "Bulk Forecast", icon: Upload},
  {href: "/projections", label: "Projections", icon: TrendingUp},
  {href: "/budget-transfer", label: "Budget Transfer", icon: ArrowRightLeft},
];

interface SidebarProps {
  open: boolean;
  onClose: () => void;
  dark: boolean;
  onToggleTheme: () => void;
}

export default function Sidebar({open, onClose, dark, onToggleTheme}: SidebarProps) {
  const pathname = usePathname();
  const [workforceOpen, setWorkforceOpen] = useState(true);
  const [analysisOpen, setAnalysisOpen] = useState(false);
  const [toolsOpen, setToolsOpen] = useState(false);
  const [userName, setUserName] = useState("Project Manager");

  useEffect(() => {
    const name = process.env.NEXT_PUBLIC_USER_NAME || "Project Manager";
    setUserName(name);
  }, []);

  // Keyboard shortcuts 1-9
  useEffect(() => {
    const allTopPages = ["/", "/traffic-light", "/fy-rollup", "/resources", "/scenarios", "/cost-calculator", "/forecast-input", "/roll-schedule", "/role-gaps"];
    const handler = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
      const n = parseInt(e.key);
      if (n >= 1 && n <= 9 && allTopPages[n - 1]) {
        window.location.href = allTopPages[n - 1];
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, []);

  const base = dark ? "bg-slate-900 border-white/10" : "bg-white border-gray-200";
  const linkBase = "flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors";
  const activeClass = dark ? "bg-indigo-600/30 text-indigo-300 font-medium" : "bg-indigo-50 text-indigo-700 font-medium";
  const inactiveClass = dark ? "text-slate-400 hover:bg-white/10 hover:text-white" : "text-gray-600 hover:bg-gray-100 hover:text-gray-900";

  const NavLink = ({href, label, icon: Icon, shortcut}: {href: string; label: string; icon: React.ComponentType<{className?: string}>; shortcut?: string}) => {
    const active = pathname === href;
    return (
      <Link href={href} className={`${linkBase} ${active ? activeClass : inactiveClass}`} onClick={onClose}>
        <Icon className="w-4 h-4 flex-shrink-0" />
        <span className="flex-1">{label}</span>
        {shortcut && <span className="text-xs opacity-40">{shortcut}</span>}
      </Link>
    );
  };

  const Section = ({label, open: isOpen, onToggle, children}: {label: string; open: boolean; onToggle: () => void; children: React.ReactNode}) => (
    <div className="mb-2">
      <button
        onClick={onToggle}
        className={`flex items-center justify-between w-full px-3 py-1.5 text-xs font-semibold uppercase tracking-wider ${dark ? "text-slate-500 hover:text-slate-400" : "text-gray-400 hover:text-gray-500"}`}
      >
        <span>{label}</span>
        {isOpen ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
      </button>
      {isOpen && <div className="space-y-0.5">{children}</div>}
    </div>
  );

  return (
    <aside className={`${base} border-r w-64 flex flex-col fixed inset-y-0 left-0 z-30 transform transition-transform duration-200 lg:translate-x-0 lg:static lg:z-auto ${open ? "translate-x-0" : "-translate-x-full"}`}>
      {/* Header */}
      <div className={`p-4 border-b ${dark ? "border-white/10" : "border-gray-200"}`}>
        <div className="flex items-center gap-2 mb-1">
          <div className="w-7 h-7 rounded-lg bg-indigo-600 flex items-center justify-center text-white text-xs font-bold">RT</div>
          <span className="font-semibold text-sm">Resource Tracker</span>
        </div>
        <p className={`text-xs ${dark ? "text-slate-500" : "text-gray-400"}`}>Accenture · SDC</p>
      </div>

      {/* Navigation */}
      <nav className="flex-1 overflow-y-auto p-3 space-y-0.5">
        {TOP_NAV.map(({key: shortcut, ...item}) => <NavLink key={item.href} {...item} shortcut={shortcut} />)}

        <div className="my-2" />

        <Section label="Workforce" open={workforceOpen} onToggle={() => setWorkforceOpen(o => !o)}>
          {WORKFORCE_NAV.map(item => <NavLink key={item.href} {...item} />)}
        </Section>

        <Section label="Analysis" open={analysisOpen} onToggle={() => setAnalysisOpen(o => !o)}>
          {ANALYSIS_NAV.map(item => <NavLink key={item.href} {...item} />)}
        </Section>

        <Section label="Tools" open={toolsOpen} onToggle={() => setToolsOpen(o => !o)}>
          {TOOLS_NAV.map(item => <NavLink key={item.href} {...item} />)}
        </Section>
      </nav>

      {/* Footer */}
      <div className={`p-3 border-t ${dark ? "border-white/10" : "border-gray-200"} space-y-2`}>
        <div className={`flex items-center gap-2 px-3 py-2 rounded-lg text-sm ${dark ? "text-slate-400" : "text-gray-600"}`}>
          <div className="w-6 h-6 rounded-full bg-indigo-600 flex items-center justify-center text-white text-xs">
            {userName.charAt(0)}
          </div>
          <span className="text-xs truncate">{userName}</span>
        </div>
        <button
          onClick={onToggleTheme}
          className={`flex items-center gap-2 w-full px-3 py-2 rounded-lg text-sm ${dark ? "text-slate-400 hover:bg-white/10" : "text-gray-600 hover:bg-gray-100"}`}
        >
          {dark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          <span className="text-xs">{dark ? "Light Mode" : "Dark Mode"}</span>
        </button>
      </div>
    </aside>
  );
}
