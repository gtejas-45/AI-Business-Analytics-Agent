import { useEffect, useState } from "react";
import {
  AlertCircle,
  ChevronDown,
  ChevronUp,
  Clock3,
  Database,
  FileDown,
  FileSpreadsheet,
  Filter,
  Loader2,
  RefreshCw,
  Trash2,
} from "lucide-react";

import {
  clearAllHistory,
  deleteDataset,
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
    ai_analysis: "bg-indigo-100 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300",
    ml_prediction: "bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300",
    ml_forecast: "bg-cyan-100 text-cyan-700 dark:bg-cyan-950 dark:text-cyan-300",
    ml_segmentation: "bg-purple-100 text-purple-700 dark:bg-purple-950 dark:text-purple-300",
    anomaly_detection: "bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300",
    kpis: "bg-violet-100 text-violet-700 dark:bg-violet-950 dark:text-violet-300",
    eda: "bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-blue-300",
    cleaning: "bg-teal-100 text-teal-700 dark:bg-teal-950 dark:text-teal-300",
    profile: "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300",
  };
  return styles[type] || "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300";
}

function getRecordSummary(item) {
  const r = item.result || {};
  if (item.analysis_type === "ai_analysis") return r.question || "AI Business Analysis";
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
  if (item.analysis_type === "kpis") return `KPI Report (${r.dataset_overview?.rows ?? "?"} rows)`;
  if (item.analysis_type === "eda") return `EDA Report (${(r.generated_charts || []).length} charts generated)`;
  if (item.analysis_type === "cleaning") return `Cleaned dataset (${r.cleaned_rows ?? "?"} rows)`;
  if (item.analysis_type === "profile") {
    const rCount = r.dataset_overview?.total_rows ?? r.dataset_overview?.rows ?? "?";
    const cCount = r.dataset_overview?.total_columns ?? r.dataset_overview?.columns ?? "?";
    return `Dataset profile (${rCount} rows, ${cCount} cols)`;
  }
  return item.analysis_type;
}

function AnalysisHistory({
  datasets = [],
  selectedDatasetId: globalDatasetId = "",
  onDatasetsChanged = () => {},
}) {
  const [filterDatasetId, setFilterDatasetId] = useState(globalDatasetId || "");
  const [filterType, setFilterType] = useState("");
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [expandedId, setExpandedId] = useState(null);
  const [deletingId, setDeletingId] = useState(null);
  const [clearingAll, setClearingAll] = useState(false);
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
        if (active) {
          setError(err.response?.data?.detail || "Unable to load analysis history.");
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

  async function handleClearAll() {
    if (!window.confirm("Clear all saved analysis history records for the current filter?")) {
      return;
    }
    try {
      setClearingAll(true);
      await clearAllHistory(filterDatasetId);
      setRefreshKey((k) => k + 1);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to clear history.");
    } finally {
      setClearingAll(false);
    }
  }

  async function handleDeleteDataset(datasetId, name) {
    if (!window.confirm(`Permanently delete "${name}" and all associated reports & history?`)) {
      return;
    }
    try {
      await deleteDataset(datasetId);
      if (filterDatasetId === datasetId) setFilterDatasetId("");
      await onDatasetsChanged();
      setRefreshKey((k) => k + 1);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to delete dataset.");
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900 dark:text-white">
            Reports, Storage & History Hub
          </h2>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Manage everything you stored, export full Executive PDF / Excel / CSV reports,
            and delete datasets or analysis history anytime.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          {history.length > 0 && (
            <button
              type="button"
              onClick={handleClearAll}
              disabled={clearingAll}
              className="inline-flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 px-4 py-2.5 text-xs font-semibold text-red-700 hover:bg-red-100 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300"
            >
              <Trash2 size={14} />
              {clearingAll ? "Clearing..." : "Clear History"}
            </button>
          )}
          <button
            type="button"
            onClick={() => setRefreshKey((k) => k + 1)}
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
          >
            <RefreshCw size={16} className={loading ? "animate-spin" : ""} />
            Refresh
          </button>
        </div>
      </div>

      {/* Stored Datasets & Reports Quick Export / Delete */}
      <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center gap-2 border-b border-slate-200 p-5 dark:border-slate-800">
          <Database size={19} className="text-indigo-600" />
          <div>
            <h3 className="font-bold text-slate-900 dark:text-white">
              Stored Datasets & Executive Reports ({datasets.length})
            </h3>
            <p className="text-xs text-slate-500">
              Download combined executive reports or delete stored datasets permanently.
            </p>
          </div>
        </div>
        {datasets.length === 0 ? (
          <p className="p-6 text-sm text-slate-500">No datasets stored in your account yet.</p>
        ) : (
          <div className="divide-y divide-slate-100 dark:divide-slate-800">
            {datasets.map((d) => {
              const id = d.dataset_id || d.id;
              return (
                <div key={id} className="flex flex-wrap items-center justify-between gap-3 px-5 py-3.5">
                  <div className="flex items-center gap-3">
                    <FileSpreadsheet size={18} className="text-indigo-600" />
                    <div>
                      <p className="text-sm font-semibold text-slate-900 dark:text-white">
                        {d.filename || d.name}
                      </p>
                      <p className="text-xs text-slate-500">
                        {d.rows} rows · {d.columns} cols {d.is_cleaned ? "· Cleaned CSV stored" : ""}
                      </p>
                    </div>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <a
                      href={getExportUrl(id, "pdf")}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold hover:bg-slate-50 dark:border-slate-700"
                    >
                      <FileDown size={13} className="text-indigo-600" />
                      Executive PDF
                    </a>
                    <a
                      href={getExportUrl(id, "excel")}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold hover:bg-slate-50 dark:border-slate-700"
                    >
                      <FileDown size={13} className="text-emerald-600" />
                      Excel
                    </a>
                    <a
                      href={getExportUrl(id, "csv")}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold hover:bg-slate-50 dark:border-slate-700"
                    >
                      <FileDown size={13} className="text-teal-600" />
                      CSV
                    </a>
                    <button
                      type="button"
                      onClick={() => handleDeleteDataset(id, d.filename || d.name)}
                      className="rounded-lg p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-600 dark:hover:bg-red-950/40"
                      title="Delete dataset permanently"
                    >
                      <Trash2 size={15} />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>

      {/* Filters */}
      <div className="grid gap-4 rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900 md:grid-cols-2">
        <div>
          <label className="mb-1.5 flex items-center gap-1.5 text-xs font-semibold uppercase text-slate-500">
            <Filter size={13} /> Filter by Dataset
          </label>
          <select
            value={filterDatasetId}
            onChange={(e) => setFilterDatasetId(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
          >
            <option value="">All Datasets</option>
            {datasets.map((d) => {
              const id = d.dataset_id || d.id;
              return <option key={id} value={id}>{d.filename || d.name}</option>;
            })}
          </select>
        </div>

        <div>
          <label className="mb-1.5 flex items-center gap-1.5 text-xs font-semibold uppercase text-slate-500">
            <Filter size={13} /> Filter by Analysis Type
          </label>
          <select
            value={filterType}
            onChange={(e) => setFilterType(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-sm dark:border-slate-700 dark:bg-slate-800"
          >
            {ANALYSIS_TYPES.map((t) => (
              <option key={t.value} value={t.value}>{t.label}</option>
            ))}
          </select>
        </div>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300">
          <AlertCircle size={18} />
          {error}
        </div>
      )}

      {loading ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center dark:border-slate-800 dark:bg-slate-900">
          <Loader2 size={32} className="mx-auto animate-spin text-indigo-600" />
          <p className="mt-3 text-sm text-slate-500">Loading your saved history...</p>
        </div>
      ) : history.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center dark:border-slate-800 dark:bg-slate-900">
          <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-600 dark:bg-indigo-950">
            <Clock3 size={32} />
          </div>
          <h3 className="mt-5 font-bold">No matching history records</h3>
          <p className="mt-2 text-sm text-slate-500">
            Run cleaning, KPIs, AI Analyst, EDA, or ML models to build your history.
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
                className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900"
              >
                <div className="flex flex-wrap items-center justify-between gap-4 p-5">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className={`rounded-full px-3 py-0.5 text-xs font-semibold ${getBadgeStyle(item.analysis_type)}`}>
                        {item.analysis_type.replaceAll("_", " ").toUpperCase()}
                      </span>
                      <span className="text-xs font-semibold text-slate-600 dark:text-slate-300">
                        {item.dataset_name}
                      </span>
                      <span className="text-xs text-slate-400">
                        · {new Date(item.created_at).toLocaleString()}
                      </span>
                    </div>
                    <h3 className="mt-2 text-base font-bold text-slate-900 dark:text-white">
                      {getRecordSummary(item)}
                    </h3>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <a
                      href={getExportUrl(item.dataset_id, "pdf")}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300"
                    >
                      <FileDown size={14} className="text-indigo-600" />
                      PDF
                    </a>
                    <button
                      type="button"
                      onClick={() => setExpandedId(isExpanded ? null : item.id)}
                      className="inline-flex items-center gap-1 rounded-lg bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-100 dark:bg-indigo-950 dark:text-indigo-300"
                    >
                      {isExpanded ? <>Hide <ChevronUp size={14} /></> : <>View Report <ChevronDown size={14} /></>}
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(item.id)}
                      disabled={deletingId === item.id}
                      className="rounded-lg p-2 text-slate-400 hover:bg-red-50 hover:text-red-600 disabled:opacity-50 dark:hover:bg-red-950/40"
                      title="Delete record"
                    >
                      <Trash2 size={16} />
                    </button>
                  </div>
                </div>

                {isExpanded && (
                  <div className="border-t border-slate-100 bg-slate-50 p-5 dark:border-slate-800 dark:bg-slate-800/40">
                    {item.analysis_type === "ai_analysis" && res.final_answer && (
                      <div className="mb-4 rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-700 dark:bg-slate-900">
                        <p className="mb-2 text-xs font-bold uppercase text-indigo-600">AI Response Summary</p>
                        <div className="whitespace-pre-wrap text-sm leading-6 text-slate-700 dark:text-slate-300">
                          {res.final_answer}
                        </div>
                      </div>
                    )}

                    {item.analysis_type === "kpis" && res.formatted_kpis?.length > 0 && (
                      <div className="mb-4 grid gap-3 sm:grid-cols-3">
                        {res.formatted_kpis.map((card) => (
                          <div key={card.key} className="rounded-xl border border-slate-200 bg-white p-3 dark:border-slate-700 dark:bg-slate-900">
                            <p className="text-xs text-slate-400">{card.label}</p>
                            <p className="mt-1 text-lg font-bold">{card.formatted_value}</p>
                          </div>
                        ))}
                      </div>
                    )}

                    {item.analysis_type === "cleaning" && res.cleaning_report?.steps_summary && (
                      <div className="mb-4 rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-700 dark:bg-slate-900">
                        <p className="mb-2 text-xs font-bold uppercase text-teal-600">Cleaning Steps</p>
                        <ul className="list-disc space-y-1 pl-5 text-xs">
                          {res.cleaning_report.steps_summary.map((s, idx) => (
                            <li key={idx}>{s}</li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {item.analysis_type === "ml_prediction" && res.metrics && (
                      <div className="mb-4 grid gap-3 sm:grid-cols-4">
                        {Object.entries(res.metrics)
                          .filter(([, v]) => typeof v !== "object" && v !== null)
                          .map(([k, v]) => (
                            <div key={k} className="rounded-xl border border-slate-200 bg-white p-3 dark:border-slate-700 dark:bg-slate-900">
                              <p className="text-xs uppercase text-slate-400">{k.replaceAll("_", " ")}</p>
                              <p className="mt-1 text-lg font-bold">{String(v)}</p>
                            </div>
                          ))}
                      </div>
                    )}

                    <details>
                      <summary className="cursor-pointer text-xs font-semibold text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200">
                        View Raw Stored JSON
                      </summary>
                      <pre className="mt-2 max-h-80 overflow-auto rounded-xl border border-slate-200 bg-white p-4 text-xs text-slate-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300">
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
