const BASE = "http://localhost:8042";

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: {"Content-Type": "application/json"},
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({detail: res.statusText}));
    throw new Error(err.detail || res.statusText);
  }
  return res.json();
}

// Types
export interface KPISummary {
  total_budget: number;
  spent_to_date: number;
  total_eac: number;
  variance: number;
  headcount: number;
  health_score: number;
  project_name: string;
  contract_label: string;
  current_month: string;
  active_workbook: string;
}

export interface RUSummary {
  ru_id: string;
  name: string;
  phase: string;
  pm: string;
  health_score: number;
  status: "red" | "amber" | "green";
  total_budget: number;
  total_actuals: number;
  total_forecast: number;
  total_eac: number;
  variance: number;
  pct_complete: number;
  headcount: number;
}

export interface Resource {
  enterprise_id: string;
  name: string;
  role: string;
  level: string;
  country: string;
  lcr: number;
  status: string;
  start_date: string;
  end_date: string;
  ru_id: string;
  is_subcontractor: boolean;
  monthly_hours?: Record<string, number>;
}

export interface HealthScore {
  ru_id: string;
  name: string;
  health_score: number;
  status: "red" | "amber" | "green";
  components: {
    variance_component: number;
    burn_rate_component: number;
    consistency_component: number;
  };
}

// Summary
export const getSummary = () => apiFetch<KPISummary>("/api/summary/");
export const getVarianceTrend = () => apiFetch<any>("/api/summary/variance-trend");
export const getFYRollup = () => apiFetch<any>("/api/summary/fy-rollup");
export const getPeriodComparison = (m1: string, m2: string) => apiFetch<any>(`/api/summary/period-comparison?month1=${m1}&month2=${m2}`);
export const getPhaseBreakdown = () => apiFetch<any>("/api/summary/phase-breakdown");

// RU
export const getRUList = async (): Promise<{rus: RUSummary[]}> => {
  const d = await apiFetch<any>("/api/ru/list");
  return {rus: Array.isArray(d) ? d : (d?.rus ?? [])};
};
export const getRUDetail = (ruId: string) => apiFetch<any>(`/api/ru/detail/${ruId}`);
export const getRUResources = async (ruId: string): Promise<{resources: Resource[]}> => {
  const d = await apiFetch<any>(`/api/ru/${ruId}/resources`);
  return {resources: Array.isArray(d) ? d : (d?.resources ?? [])};
};
export const getRUMonthly = (ruId: string) => apiFetch<any>(`/api/ru/${ruId}/monthly`);

// Resources
export const getAllResources = async (params?: Record<string, string>): Promise<{resources: Resource[]}> => {
  const qs = params ? "?" + new URLSearchParams(params).toString() : "";
  const d = await apiFetch<any>(`/api/resources/all${qs}`);
  return {resources: Array.isArray(d) ? d : (d?.resources ?? [])};
};
export const getResourcesByLevel = () => apiFetch<any>("/api/resources/by-level");
export const getResourcesByLocation = () => apiFetch<any>("/api/resources/by-location");
export const getVacancies = () => apiFetch<any>("/api/resources/vacancies");
export const getRollSchedule = () => apiFetch<any>("/api/resources/roll-schedule");
export const getTimeline = () => apiFetch<any>("/api/resources/timeline");
export const getTimelineGantt = () => apiFetch<any>("/api/resources/timeline-gantt");
export const getRateCardAnalysis = () => apiFetch<any>("/api/resources/rate-card-analysis");
export const getResourceMatrix = () => apiFetch<any>("/api/resources/matrix");
export const getMatrixCell = (ruId: string, level: string) => apiFetch<any>(`/api/resources/matrix/cell?ru_id=${encodeURIComponent(ruId)}&level=${encodeURIComponent(level)}`);
export const getOptimizeAllocation = () => apiFetch<any>("/api/resources/optimize-allocation");
export const getEstimate = (p: {role: string; level: string; country: string; months: number}) =>
  apiFetch<any>(`/api/resources/estimate?role=${p.role}&level=${p.level}&country=${p.country}&months=${p.months}`);
export const getRoleGap = () => apiFetch<any>("/api/resources/role-gap");
export const getHeadcountTrend = () => apiFetch<any>("/api/resources/headcount-trend");

// Insights
export const getPortfolioInsights = () => apiFetch<any>("/api/insights/portfolio");
export const getHealthScores = async (): Promise<{scores: HealthScore[]}> => {
  const d = await apiFetch<any>("/api/insights/health-scores");
  return {scores: Array.isArray(d) ? d : (d?.scores ?? [])};
};
export const getNarrative = () => apiFetch<{narrative: string}>("/api/insights/narrative");
export const getAnomalies = () => apiFetch<any>("/api/insights/anomalies");
export const getRUInsights = (ruId: string) => apiFetch<any>(`/api/insights/${ruId}`);

// Forecast
export const getForecastPortfolio = () => apiFetch<any>("/api/forecast/portfolio");
export const getForecastForRU = (ruId: string) => apiFetch<any>(`/api/forecast/${ruId}`);
export const getForecastAccuracy = () => apiFetch<any>("/api/forecast/accuracy");
export const getContractCountdown = () => apiFetch<any>("/api/forecast/contract-countdown");
export const getProjections = () => apiFetch<any>("/api/forecast/contract-countdown");
export const saveForecastVersion = (data: any) => apiFetch<any>("/api/forecast/forecast-versions/save", {method: "POST", body: JSON.stringify(data)});
export const previewForecast = (data: any) => apiFetch<any>("/api/forecast/preview", {method: "POST", body: JSON.stringify(data)});
export const bulkPreviewForecast = (data: any) => apiFetch<any>("/api/forecast/bulk-preview", {method: "POST", body: JSON.stringify(data)});

// Scenarios
export const calculateScenario = (data: any) => apiFetch<any>("/api/scenarios/calculate", {method: "POST", body: JSON.stringify(data)});
export const saveScenario = (data: any) => apiFetch<any>("/api/scenarios/save", {method: "POST", body: JSON.stringify(data)});
export const getSavedScenarios = () => apiFetch<any>("/api/scenarios/saved");
export const deleteScenario = (id: string) => apiFetch<any>(`/api/scenarios/saved/${id}`, {method: "DELETE"});
export const getTransferPreview = (data: any) => apiFetch<any>("/api/scenarios/transfer-preview", {method: "POST", body: JSON.stringify(data)});
export const getRUResourcesForScenario = (ruId: string) => apiFetch<any>(`/api/scenarios/ru-resources/${ruId}`);

// Commentary
export const getComments = (ruId: string, month: string) => apiFetch<any>(`/api/commentary/get?ru_id=${ruId}&month=${month}`);
export const saveComment = (data: any) => apiFetch<any>("/api/commentary/save", {method: "POST", body: JSON.stringify(data)});
export const addReply = (data: any) => apiFetch<any>("/api/commentary/reply", {method: "POST", body: JSON.stringify(data)});

// Search
export const globalSearch = (q: string) => apiFetch<any>(`/api/search?q=${encodeURIComponent(q)}`);

// File management
export const getFileInfo = () => apiFetch<any>("/api/file/info");
export const reloadFile = () => apiFetch<any>("/api/file/reload", {method: "POST"});
export const regenerateSample = (rus: number = 5) => apiFetch<any>(`/api/sample/regenerate?rus=${rus}`, {method: "POST"});

// Org
export const getOrgChart = () => apiFetch<any>("/api/org/chart");

// Upload helper
export const uploadFile = async (file: File) => {
  const fd = new FormData();
  fd.append("file", file);
  const res = await fetch(`${BASE}/api/file/upload`, {method: "POST", body: fd});
  return res.json();
};

// Helpers
export function formatCurrency(n: number): string {
  if (Math.abs(n) >= 1_000_000) return `$${(n / 1_000_000).toFixed(1)}M`;
  if (Math.abs(n) >= 1_000) return `$${(n / 1_000).toFixed(0)}K`;
  return `$${n.toFixed(0)}`;
}
export function formatPercent(n: number): string {
  return `${n.toFixed(1)}%`;
}
export function healthColor(status: string) {
  if (status === "green") return "text-green-400";
  if (status === "amber") return "text-amber-400";
  return "text-red-400";
}
export function healthBg(status: string) {
  if (status === "green") return "bg-green-500/20 border-green-500/40";
  if (status === "amber") return "bg-amber-500/20 border-amber-500/40";
  return "bg-red-500/20 border-red-500/40";
}
