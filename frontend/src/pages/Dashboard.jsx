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
  Upload,
} from "lucide-react";

import MetricCard from "../components/MetricCard";
import QuickAction from "../components/QuickAction";
import { getDashboardStats, getExportUrl } from "../services/api";

function formatTypeBadge(type) {
  const labels = {
    ai_analysis: { text: "AI Analysis", cls: "bg-indigo-50 text-indigo-700" },
    ml_prediction: { text: "ML Model", cls: "bg-emerald-50 text-emerald-700" },
    ml_forecast: { text: "Forecast", cls: "bg-cyan-50 text-cyan-700" },
    ml_segmentation: { text: "Segmentation", cls: "bg-purple-50 text-purple-700" },
    anomaly_detection: { text: "Anomalies", cls: "bg-amber-50 text-amber-700" },
    eda: { text: "EDA", cls: "bg-blue-50 text-blue-700" },
    kpis: { text: "KPIs", cls: "bg-violet-50 text-violet-700" },
    cleaning: { text: "Cleaning", cls: "bg-teal-50 text-teal-700" },
    profile: { text: "Profile", cls: "bg-slate-100 text-slate-700" },
  };
  return labels[type] || { text: type, cls: "bg-slate-100 text-slate-700" };
}

function Dashboard({ datasets = [], datasetsLoading = false, onUploadClick }) {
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
        console.error("Dashboard stats error:", err);
        if (active) {
          setStatsError("Could not load live statistics from the backend.");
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

  const latestDataset = datasets[0];
  const latestDatasetId = latestDataset?.dataset_id || latestDataset?.id;

  return (
    <div className="space-y-8">
      <section className="flex flex-col justify-between gap-5 md:flex-row md:items-center">
        <div>
          <div className="mb-2 flex items-center gap-2 text-sm font-medium text-indigo-600">
            <Sparkles size={16} />
            AI-powered business intelligence
          </div>

          <h2 className="text-3xl font-bold tracking-tight">
            Welcome to InsightForge AI
          </h2>

          <p className="mt-2 text-sm text-slate-500">
            Turn your business data into meaningful decisions.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {latestDatasetId && (
            <a
              href={getExportUrl(latestDatasetId, "pdf")}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-700 shadow-sm hover:bg-slate-50"
            >
              <FileDown size={17} className="text-indigo-600" />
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
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">
          {statsError}
        </div>
      )}

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          title="Total Datasets"
          value={
            statsLoading || datasetsLoading
              ? "..."
              : (stats?.total_datasets ?? datasets.length)
          }
          subtitle="Datasets stored in PostgreSQL"
          icon={Database}
          iconColor="bg-blue-50 text-blue-600"
        />

        <MetricCard
          title="Analyses Completed"
          value={statsLoading ? "..." : (stats?.analyses_completed ?? 0)}
          subtitle="Profiling, EDA, KPI & AI runs"
          icon={Activity}
          iconColor="bg-violet-50 text-violet-600"
        />

        <MetricCard
          title="AI Insights"
          value={statsLoading ? "..." : (stats?.ai_insights ?? 0)}
          subtitle="Multi-agent business reports"
          icon={Sparkles}
          iconColor="bg-amber-50 text-amber-600"
        />

        <MetricCard
          title="ML Predictions"
          value={statsLoading ? "..." : (stats?.ml_predictions ?? 0)}
          subtitle="Trained models, forecasts & clusters"
          icon={BrainCircuit}
          iconColor="bg-emerald-50 text-emerald-600"
        />
      </section>

      <section className="grid gap-6 xl:grid-cols-3">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm xl:col-span-2">
          <div className="mb-5 flex items-center justify-between">
            <div>
              <h3 className="font-bold">Upload your business data</h3>
              <p className="mt-1 text-sm text-slate-500">
                Select a CSV or Excel dataset to get started.
              </p>
            </div>

            <FileSpreadsheet className="text-indigo-600" size={24} />
          </div>

          <button
            type="button"
            onClick={onUploadClick}
            className="flex w-full flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 bg-slate-50 px-5 py-10 text-center transition hover:border-indigo-400 hover:bg-indigo-50/40"
          >
            <div className="mb-4 rounded-2xl bg-indigo-100 p-4 text-indigo-600">
              <Upload size={28} />
            </div>

            <p className="font-semibold">Click to select your dataset</p>
            <p className="mt-2 text-sm text-slate-500">
              Supported formats: CSV, XLS, XLSX (up to 20 MB)
            </p>
            <span className="mt-4 rounded-lg bg-white px-4 py-2 text-sm font-semibold text-indigo-600 shadow-sm">
              Browse Files
            </span>
          </button>

          <p className="mt-4 text-xs text-slate-500">
            {datasets.length} dataset(s) available in workspace.
          </p>
        </div>

        <div className="rounded-2xl bg-gradient-to-br from-indigo-600 to-violet-700 p-6 text-white shadow-lg">
          <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-xl bg-white/15">
            <Bot size={27} />
          </div>

          <p className="text-sm text-indigo-100">
            Your AI business assistant
          </p>

          <h3 className="mt-2 text-2xl font-bold">
            Ask questions. Discover insights.
          </h3>

          <p className="mt-3 text-sm leading-6 text-indigo-100">
            Analyze performance, identify unusual patterns, understand
            business risks, and get actionable recommendations.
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

      <section className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="font-bold">Recent Activity</h3>
              <p className="mt-1 text-sm text-slate-500">
                Your latest workspace analyses from PostgreSQL
              </p>
            </div>
            <button
              type="button"
              onClick={() => navigate("/history")}
              className="text-xs font-semibold text-indigo-600 hover:text-indigo-700"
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
                Your analysis history will appear here.
              </p>
            </div>
          ) : (
            <div className="mt-4 divide-y divide-slate-100">
              {stats.recent_activity.slice(0, 6).map((item) => {
                const badge = formatTypeBadge(item.analysis_type);
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => navigate("/history")}
                    className="flex w-full items-start justify-between gap-3 py-3 text-left transition hover:bg-slate-50"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span
                          className={`rounded-md px-2 py-0.5 text-[11px] font-semibold ${badge.cls}`}
                        >
                          {badge.text}
                        </span>
                        <span className="truncate text-xs font-medium text-slate-500">
                          {item.dataset_name}
                        </span>
                      </div>
                      <p className="mt-1 truncate text-sm font-medium text-slate-800">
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

        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h3 className="font-bold">Quick Actions</h3>
          <p className="mt-1 text-sm text-slate-500">
            Start working with your data
          </p>

          <div className="mt-5 space-y-3">
            <QuickAction
              icon={Database}
              title="Explore Datasets"
              description="Profile, clean, and manage your datasets"
              onClick={() => navigate("/datasets")}
            />

            <QuickAction
              icon={Bot}
              title="Ask AI Analyst"
              description="Ask questions about your business"
              onClick={() => navigate("/ai-analyst")}
            />

            <QuickAction
              icon={BarChart3}
              title="View Visualizations"
              description="Explore interactive charts and EDA trends"
              onClick={() => navigate("/visualizations")}
            />

            <QuickAction
              icon={BrainCircuit}
              title="ML Predictions & Forecasting"
              description="Train models, forecast metrics, and detect anomalies"
              onClick={() => navigate("/ml-predictions")}
            />
          </div>
        </div>
      </section>

      <footer className="border-t border-slate-200 py-5 text-center text-xs text-slate-400">
        InsightForge AI · Autonomous Multi-Agent Business Intelligence Platform
      </footer>
    </div>
  );
}

export default Dashboard;