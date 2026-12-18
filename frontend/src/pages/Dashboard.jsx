import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Bot,
  BrainCircuit,
  Clock3,
  Database,
  FileDown,
  FileSpreadsheet,
  Loader2,
  Plus,
  Sparkles,
  TrendingUp,
  Upload,
  Wand2,
} from "lucide-react";

import MetricCard from "../components/MetricCard";
import QuickAction from "../components/QuickAction";
import { getDashboardStats, getExportUrl } from "../services/api";

function formatTypeBadge(type) {
  const labels = {
    ai_analysis: { text: "AI Analysis", cls: "bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300" },
    ml_prediction: { text: "ML Model", cls: "bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300" },
    ml_forecast: { text: "Forecast", cls: "bg-cyan-50 text-cyan-700 dark:bg-cyan-950 dark:text-cyan-300" },
    ml_segmentation: { text: "Segmentation", cls: "bg-purple-50 text-purple-700 dark:bg-purple-950 dark:text-purple-300" },
    anomaly_detection: { text: "Anomalies", cls: "bg-amber-50 text-amber-700 dark:bg-amber-950 dark:text-amber-300" },
    eda: { text: "EDA", cls: "bg-blue-50 text-blue-700 dark:bg-blue-950 dark:text-blue-300" },
    kpis: { text: "KPIs", cls: "bg-violet-50 text-violet-700 dark:bg-violet-950 dark:text-violet-300" },
    cleaning: { text: "Cleaning", cls: "bg-teal-50 text-teal-700 dark:bg-teal-950 dark:text-teal-300" },
    profile: { text: "Profile", cls: "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300" },
  };
  return labels[type] || { text: type, cls: "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300" };
}

function Dashboard({
  user,
  datasets = [],
  datasetsLoading = false,
  selectedDatasetId = "",
  onUploadClick,
}) {
  const navigate = useNavigate();
  const [stats, setStats] = useState(null);
  const [statsLoading, setStatsLoading] = useState(true);
  const [statsError, setStatsError] = useState("");

  useEffect(() => {
    let active = true;
    async function loadStats() {
      try {
        setStatsLoading(true);
        setStatsError("");
        const data = await getDashboardStats();
        if (active) setStats(data);
      } catch (err) {
        if (active) {
          setStatsError(err.response?.data?.detail || "Could not load live statistics from the backend.");
        }
      } finally {
        if (active) setStatsLoading(false);
      }
    }
    loadStats();
    return () => {
      active = false;
    };
  }, [datasets.length]);

  const activeDatasetId =
    selectedDatasetId || datasets[0]?.dataset_id || datasets[0]?.id;

  return (
    <div className="space-y-8">
      <section className="flex flex-col justify-between gap-5 md:flex-row md:items-center">
        <div>
          <div className="mb-2 flex items-center gap-2 text-sm font-medium text-indigo-600 dark:text-indigo-400">
            <Sparkles size={16} />
            Welcome back, {user?.full_name || "Analyst"}
          </div>

          <h2 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
            InsightForge AI Command Center
          </h2>

          <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
            Purpose: <strong className="text-slate-700 dark:text-slate-200">{user?.purpose || "Business Analytics"}</strong>
            {" · "}All your datasets, cleaning logs, ML models, and reports are saved privately.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {activeDatasetId && (
            <a
              href={getExportUrl(activeDatasetId, "pdf")}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-700 shadow-sm hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
            >
              <FileDown size={17} className="text-indigo-600 dark:text-indigo-400" />
              Export Executive PDF
            </a>
          )}

          <button
            type="button"
            onClick={onUploadClick}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-semibold text-white shadow-lg hover:bg-indigo-700"
          >
            <Plus size={18} />
            Upload Dataset
          </button>
        </div>
      </section>

      {statsError && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-200">
          {statsError}
        </div>
      )}

      {/* Workspace KPIs */}
      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          title="My Datasets"
          value={statsLoading || datasetsLoading ? "..." : (stats?.total_datasets ?? datasets.length)}
          subtitle={`${stats?.cleaned_datasets ?? 0} cleaned & ready`}
          icon={Database}
          iconColor="bg-blue-50 text-blue-600 dark:bg-blue-950/60 dark:text-blue-400"
        />

        <MetricCard
          title="Analyses Completed"
          value={statsLoading ? "..." : (stats?.analyses_completed ?? 0)}
          subtitle="Profiling, cleaning, EDA, KPI & AI runs"
          icon={Activity}
          iconColor="bg-violet-50 text-violet-600 dark:bg-violet-950/60 dark:text-violet-400"
        />

        <MetricCard
          title="AI Analyst Queries"
          value={statsLoading ? "..." : (stats?.ai_insights ?? 0)}
          subtitle="Dataset-grounded answers & insights"
          icon={Sparkles}
          iconColor="bg-amber-50 text-amber-600 dark:bg-amber-950/60 dark:text-amber-400"
        />

        <MetricCard
          title="ML Models & Forecasts"
          value={statsLoading ? "..." : (stats?.ml_predictions ?? 0)}
          subtitle="Trained models, forecasts & anomalies"
          icon={BrainCircuit}
          iconColor="bg-emerald-50 text-emerald-600 dark:bg-emerald-950/60 dark:text-emerald-400"
        />
      </section>

      {/* Connected End-to-End Pipeline Modules */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h3 className="font-bold text-slate-900 dark:text-white">
              Complete Analytics Modules
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Jump directly to any working stage of your data intelligence pipeline.
            </p>
          </div>
        </div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { label: "1. Datasets & Profile", path: "/datasets", icon: Database, desc: "Upload, preview & profile", color: "text-blue-600" },
            { label: "2. Data Cleaning Studio", path: "/cleaning", icon: Wand2, desc: "Groq AI + outlier capping", color: "text-teal-600" },
            { label: "3. Smart KPI Dashboard", path: "/kpis", icon: TrendingUp, desc: "Formatted business metrics", color: "text-emerald-600" },
            { label: "4. AI Business Analyst", path: "/ai-analyst", icon: Bot, desc: "Direct Q&A from your data", color: "text-indigo-600" },
            { label: "5. Visualizations & EDA", path: "/visualizations", icon: BarChart3, desc: "Interactive charts & heatmaps", color: "text-violet-600" },
            { label: "6. ML Predictions Studio", path: "/ml-predictions", icon: BrainCircuit, desc: "Correlations & 17+ models", color: "text-amber-600" },
            { label: "7. Reports & Storage", path: "/history", icon: Clock3, desc: "PDF/Excel/CSV & delete", color: "text-rose-600" },
            { label: "8. Settings & Theme", path: "/settings", icon: Sparkles, desc: "Dark mode, profile & AI mode", color: "text-slate-600 dark:text-slate-300" },
          ].map((mod) => {
            const Icon = mod.icon;
            return (
              <button
                key={mod.path}
                type="button"
                onClick={() => navigate(mod.path)}
                className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 text-left transition hover:border-indigo-400 hover:bg-indigo-50/50 dark:border-slate-800 dark:bg-slate-800/40 dark:hover:border-indigo-600"
              >
                <Icon size={20} className={mod.color} />
                <p className="mt-2.5 text-sm font-bold text-slate-900 dark:text-white">
                  {mod.label}
                </p>
                <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                  {mod.desc}
                </p>
              </button>
            );
          })}
        </div>
      </section>

      {/* Upload + AI Analyst Promo */}
      <section className="grid gap-6 xl:grid-cols-3">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900 xl:col-span-2">
          <div className="mb-5 flex items-center justify-between">
            <div>
              <h3 className="font-bold text-slate-900 dark:text-white">Upload New Dataset</h3>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                Any unknown CSV or Excel dataset is automatically profiled and stored to your account.
              </p>
            </div>
            <FileSpreadsheet className="text-indigo-600" size={24} />
          </div>

          <button
            type="button"
            onClick={onUploadClick}
            className="flex w-full flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 bg-slate-50 px-5 py-10 text-center transition hover:border-indigo-400 hover:bg-indigo-50/40 dark:border-slate-700 dark:bg-slate-800/40 dark:hover:border-indigo-500"
          >
            <div className="mb-4 rounded-2xl bg-indigo-100 p-4 text-indigo-600 dark:bg-indigo-950 dark:text-indigo-400">
              <Upload size={28} />
            </div>
            <p className="font-semibold text-slate-900 dark:text-white">Click to select your dataset</p>
            <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
              Supported formats: CSV, XLS, XLSX (up to 20 MB)
            </p>
            <span className="mt-4 rounded-lg bg-white px-4 py-2 text-sm font-semibold text-indigo-600 shadow-sm dark:bg-slate-900 dark:text-indigo-400">
              Browse Files
            </span>
          </button>

          <p className="mt-4 text-xs text-slate-500 dark:text-slate-400">
            {datasets.length} dataset(s) stored in your personal workspace.
          </p>
        </div>

        <div className="rounded-2xl bg-gradient-to-br from-indigo-600 to-violet-700 p-6 text-white shadow-lg">
          <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-xl bg-white/15">
            <Bot size={27} />
          </div>
          <p className="text-sm text-indigo-100">Dataset-Grounded Assistant</p>
          <h3 className="mt-2 text-2xl font-bold">
            Ask questions. Get direct answers.
          </h3>
          <p className="mt-3 text-sm leading-6 text-indigo-100">
            Query your uploaded datasets in plain English with Groq AI tool calling or fast deterministic
            analytics—never hallucinating outside your data.
          </p>
          <button
            type="button"
            onClick={() => navigate("/ai-analyst")}
            className="mt-6 w-full rounded-xl bg-white px-4 py-3 text-sm font-bold text-indigo-700 hover:bg-indigo-50"
          >
            Open AI Analyst →
          </button>
        </div>
      </section>

      {/* Recent Activity & Quick Actions */}
      <section className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="font-bold text-slate-900 dark:text-white">Recent Activity</h3>
              <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
                Your latest saved runs from PostgreSQL
              </p>
            </div>
            <button
              type="button"
              onClick={() => navigate("/history")}
              className="text-xs font-semibold text-indigo-600 hover:text-indigo-700 dark:text-indigo-400"
            >
              View All →
            </button>
          </div>

          {statsLoading ? (
            <div className="flex items-center justify-center py-12 text-slate-400">
              <Loader2 className="animate-spin" size={24} />
            </div>
          ) : (stats?.recent_activity || []).length === 0 ? (
            <div className="flex flex-col items-center py-10 text-center">
              <Clock3 size={30} className="text-slate-400" />
              <p className="mt-4 text-sm font-semibold">No recent activity</p>
              <p className="mt-1 text-xs text-slate-500">
                Upload a dataset and run an analysis to see history here.
              </p>
            </div>
          ) : (
            <div className="mt-4 divide-y divide-slate-100 dark:divide-slate-800">
              {stats.recent_activity.slice(0, 6).map((item) => {
                const badge = formatTypeBadge(item.analysis_type);
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => navigate("/history")}
                    className="flex w-full items-start justify-between gap-3 py-3 text-left transition hover:bg-slate-50 dark:hover:bg-slate-800/40"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className={`rounded-md px-2 py-0.5 text-[11px] font-semibold ${badge.cls}`}>
                          {badge.text}
                        </span>
                        <span className="truncate text-xs font-medium text-slate-500 dark:text-slate-400">
                          {item.dataset_name}
                        </span>
                      </div>
                      <p className="mt-1 truncate text-sm font-medium text-slate-800 dark:text-slate-200">
                        {item.summary}
                      </p>
                    </div>
                    <span className="shrink-0 text-[11px] text-slate-400">
                      {new Date(item.created_at).toLocaleDateString()}
                    </span>
                  </button>
                );
              })}
            </div>
          )}
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <h3 className="font-bold text-slate-900 dark:text-white">Quick Actions</h3>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Jump straight into your analytics workflow
          </p>

          <div className="mt-5 space-y-3">
            <QuickAction
              icon={Wand2}
              title="Clean & Prepare Data"
              description="Run Groq AI or rule-based cleaning on your dataset"
              onClick={() => navigate("/cleaning")}
            />
            <QuickAction
              icon={TrendingUp}
              title="View Formatted KPIs"
              description="Calculate business & general metrics with AI mapping"
              onClick={() => navigate("/kpis")}
            />
            <QuickAction
              icon={BarChart3}
              title="Interactive Visualizations"
              description="Explore charts, distributions, and correlations"
              onClick={() => navigate("/visualizations")}
            />
            <QuickAction
              icon={BrainCircuit}
              title="ML Predictions & Correlations"
              description="Inspect feature correlations and compare 17+ ML models"
              onClick={() => navigate("/ml-predictions")}
            />
          </div>
        </div>
      </section>

      <footer className="border-t border-slate-200 py-5 text-center text-xs text-slate-400 dark:border-slate-800">
        InsightForge AI · Founded by Tejas Gaikwad · Turning Data into Intelligence
      </footer>
    </div>
  );
}

export default Dashboard;
