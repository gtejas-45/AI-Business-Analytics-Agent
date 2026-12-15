import { useEffect, useState } from "react";
import {
  Clock3,
  FileDown,
  Filter,
  Loader2,
  Trash2,
  ChevronDown,
  ChevronUp,
  AlertCircle,
  RefreshCw,
} from "lucide-react";

import {
  deleteHistoryItem,
  getAllHistory,
  getExportUrl,
} from "../services/api";

const ANALYSIS_TYPES = [
  { value: "", label: "All Types" },
  { value: "ai_analysis", label: "AI Conversations" },
  { value: "ml_prediction", label: "ML Predictions" },
  { value: "ml_forecast", label: "Forecasting" },
  { value: "ml_segmentation", label: "Segmentation" },
  { value: "anomaly_detection", label: "Anomaly Detection" },
  { value: "kpis", label: "KPI Reports" },
  { value: "eda", label: "EDA Reports" },
  { value: "cleaning", label: "Data Cleaning" },
  { value: "profile", label: "Dataset Profiles" },
];

function getBadgeStyle(type) {
  const styles = {
    ai_analysis: "bg-indigo-100 text-indigo-700",
    ml_prediction: "bg-emerald-100 text-emerald-700",
    ml_forecast: "bg-cyan-100 text-cyan-700",
    ml_segmentation: "bg-purple-100 text-purple-700",
    anomaly_detection: "bg-amber-100 text-amber-700",
    kpis: "bg-violet-100 text-violet-700",
    eda: "bg-blue-100 text-blue-700",
    cleaning: "bg-teal-100 text-teal-700",
    profile: "bg-slate-100 text-slate-700",
  };
  return styles[type] || "bg-slate-100 text-slate-700";
}

function getRecordSummary(item) {
  const r = item.result || {};
  if (item.analysis_type === "ai_analysis") {
    return r.question || "AI Business Analysis";
  }
  if (item.analysis_type === "ml_prediction") {
    return `Target: ${r.target_column || "?"} (${r.task_type || "model"} · ${r.model_name || ""})`;
  }
  if (item.analysis_type === "ml_forecast") {
    return `Forecasting ${r.metric_column || "metric"} for ${r.periods || "?"} periods`;
  }
  if (item.analysis_type === "ml_segmentation") {
    return `${r.n_clusters || "?"} segments across ${r.total_records || "?"} records`;
  }
  if (item.analysis_type === "anomaly_detection") {
    return `Detected ${r.anomalies_detected ?? r.anomaly_count ?? 0} unusual records`;
  }
  if (item.analysis_type === "kpis") {
    return `KPI calculation (${r.dataset_overview?.rows ?? "?"} rows)`;
  }
  if (item.analysis_type === "eda") {
    return `EDA report (${(r.generated_charts || []).length} charts generated)`;
  }
  if (item.analysis_type === "cleaning") {
    return `Cleaned dataset (${r.cleaned_rows ?? "?"} rows remaining)`;
  }
  if (item.analysis_type === "profile") {
    const rCount = r.dataset_overview?.total_rows ?? r.dataset_overview?.rows ?? "?";
    const cCount = r.dataset_overview?.total_columns ?? r.dataset_overview?.columns ?? "?";
    return `Dataset profile (${rCount} rows, ${cCount} cols)`;
  }
  return item.analysis_type;
}

function AnalysisHistory({ datasets = [], selectedDatasetId: globalDatasetId = "" }) {
  const [filterDatasetId, setFilterDatasetId] = useState(globalDatasetId || "");
  const [filterType, setFilterType] = useState("");
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [expandedId, setExpandedId] = useState(null);
  const [deletingId, setDeletingId] = useState(null);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    let active = true;
    async function fetchHistory() {
      try {
        setLoading(true);
        setError("");
        const data = await getAllHistory({
          datasetId: filterDatasetId,
          analysisType: filterType,
          limit: 50,
        });
        if (active) setHistory(data || []);
      } catch (err) {
        console.error("History fetch error:", err);
        if (active) {
          setError(
            err.response?.data?.detail || "Unable to load analysis history."
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    fetchHistory();
    return () => {
      active = false;
    };
  }, [filterDatasetId, filterType, refreshKey]);

  function loadHistory() {
    setRefreshKey((k) => k + 1);
  }

  async function handleDelete(id) {
    try {
      setDeletingId(id);
      await deleteHistoryItem(id);
      setHistory((prev) => prev.filter((item) => item.id !== id));
      if (expandedId === id) setExpandedId(null);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to delete history entry.");
    } finally {
      setDeletingId(null);
    }
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">Analysis History</h2>
          <p className="mt-1 text-sm text-slate-500">
            Review previous AI conversations, ML models, KPI calculations, and export reports.
          </p>
        </div>

        <button
          type="button"
          onClick={loadHistory}
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50"
        >
          <RefreshCw size={16} className={loading ? "animate-spin" : ""} />
          Refresh
        </button>
      </div>

      {/* Filters */}
      <div className="grid gap-4 rounded-2xl border border-slate-200 bg-white p-5 md:grid-cols-2">
        <div>
          <label className="mb-1.5 flex items-center gap-1.5 text-xs font-semibold uppercase text-slate-500">
            <Filter size={13} />
            Filter by Dataset
          </label>
          <select
            value={filterDatasetId}
            onChange={(e) => setFilterDatasetId(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm outline-none focus:border-indigo-500"
          >
            <option value="">All Datasets</option>
            {datasets.map((d) => {
              const id = d.dataset_id || d.id;
              return (
                <option key={id} value={id}>
                  {d.filename || d.name}
                </option>
              );
            })}
          </select>
        </div>

        <div>
          <label className="mb-1.5 flex items-center gap-1.5 text-xs font-semibold uppercase text-slate-500">
            <Filter size={13} />
            Filter by Analysis Type
          </label>
          <select
            value={filterType}
            onChange={(e) => setFilterType(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm outline-none focus:border-indigo-500"
          >
            {ANALYSIS_TYPES.map((t) => (
              <option key={t.value} value={t.value}>
                {t.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Error */}
      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          <AlertCircle size={18} />
          {error}
        </div>
      )}

      {/* Loading */}
      {loading ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center">
          <Loader2 size={32} className="mx-auto animate-spin text-indigo-600" />
          <p className="mt-3 text-sm text-slate-500">
            Loading analysis history from PostgreSQL...
          </p>
        </div>
      ) : history.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center">
          <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-600">
            <Clock3 size={32} />
          </div>
          <h3 className="mt-5 font-bold text-slate-900">
            No matching history records
          </h3>
          <p className="mt-2 text-sm text-slate-500">
            Run an AI analysis, ML prediction, KPI check, or EDA report to see it recorded here.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {history.map((item) => {
            const isExpanded = expandedId === item.id;
            const res = item.result || {};
            return (
              <div
                key={item.id}
                className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm"
              >
                <div className="flex flex-wrap items-center justify-between gap-4 p-5">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span
                        className={`rounded-full px-3 py-0.5 text-xs font-semibold ${getBadgeStyle(
                          item.analysis_type
                        )}`}
                      >
                        {item.analysis_type.replaceAll("_", " ").toUpperCase()}
                      </span>
                      <span className="text-xs font-semibold text-slate-600">
                        {item.dataset_name}
                      </span>
                      <span className="text-xs text-slate-400">
                        · {new Date(item.created_at).toLocaleString()}
                      </span>
                    </div>

                    <h3 className="mt-2 text-base font-bold text-slate-900">
                      {getRecordSummary(item)}
                    </h3>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <a
                      href={getExportUrl(item.dataset_id, "pdf")}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-50"
                    >
                      <FileDown size={14} className="text-indigo-600" />
                      PDF
                    </a>

                    <button
                      type="button"
                      onClick={() =>
                        setExpandedId(isExpanded ? null : item.id)
                      }
                      className="inline-flex items-center gap-1 rounded-lg bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-100"
                    >
                      {isExpanded ? (
                        <>
                          Hide <ChevronUp size={14} />
                        </>
                      ) : (
                        <>
                          View Details <ChevronDown size={14} />
                        </>
                      )}
                    </button>

                    <button
                      type="button"
                      onClick={() => handleDelete(item.id)}
                      disabled={deletingId === item.id}
                      className="rounded-lg p-2 text-slate-400 hover:bg-red-50 hover:text-red-600 disabled:opacity-50"
                      title="Delete record"
                    >
                      <Trash2 size={16} />
                    </button>
                  </div>
                </div>

                {isExpanded && (
                  <div className="border-t border-slate-100 bg-slate-50 p-5">
                    {item.analysis_type === "ai_analysis" && res.final_answer && (
                      <div className="mb-4 rounded-xl border border-slate-200 bg-white p-4">
                        <p className="mb-2 text-xs font-bold uppercase text-indigo-600">
                          AI Response Summary
                        </p>
                        <div className="whitespace-pre-wrap text-sm leading-6 text-slate-700">
                          {res.final_answer}
                        </div>
                      </div>
                    )}

                    {item.analysis_type === "ml_prediction" && res.metrics && (
                      <div className="mb-4 grid gap-3 sm:grid-cols-3">
                        {Object.entries(res.metrics)
                          .filter(([, v]) => typeof v !== "object")
                          .map(([k, v]) => (
                            <div
                              key={k}
                              className="rounded-xl border border-slate-200 bg-white p-3"
                            >
                              <p className="text-xs uppercase text-slate-400">
                                {k.replaceAll("_", " ")}
                              </p>
                              <p className="mt-1 text-lg font-bold text-slate-900">
                                {String(v)}
                              </p>
                            </div>
                          ))}
                      </div>
                    )}

                    <details>
                      <summary className="cursor-pointer text-xs font-semibold text-slate-500 hover:text-slate-800">
                        View Raw Stored JSON
                      </summary>
                      <pre className="mt-2 max-h-80 overflow-auto rounded-xl border border-slate-200 bg-white p-4 text-xs text-slate-600">
                        {JSON.stringify(res, null, 2)}
                      </pre>
                    </details>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default AnalysisHistory;