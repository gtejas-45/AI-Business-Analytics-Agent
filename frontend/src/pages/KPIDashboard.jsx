import { useState } from "react";
import {
  Activity,
  AlertCircle,
  BarChart3,
  BrainCircuit,
  Calculator,
  CheckCircle2,
  Database,
  LoaderCircle,
  Play,
  ShieldCheck,
  TrendingUp,
} from "lucide-react";

import { getKpis } from "../services/api";

function formatNumber(value) {
  if (value === null || value === undefined) return "Not available";
  if (typeof value !== "number") return String(value);
  return value.toLocaleString("en-US", { maximumFractionDigits: 2 });
}

function formatLabel(value) {
  return String(value)
    .replace(/_/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function FormattedKPICard({ card }) {
  const categoryColors = {
    Revenue: "bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300",
    Profitability: "bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300",
    Cost: "bg-rose-50 text-rose-700 dark:bg-rose-950 dark:text-rose-300",
    Efficiency: "bg-violet-50 text-violet-700 dark:bg-violet-950 dark:text-violet-300",
    Volume: "bg-blue-50 text-blue-700 dark:bg-blue-950 dark:text-blue-300",
    Workforce: "bg-cyan-50 text-cyan-700 dark:bg-cyan-950 dark:text-cyan-300",
    Finance: "bg-amber-50 text-amber-700 dark:bg-amber-950 dark:text-amber-300",
    Customers: "bg-teal-50 text-teal-700 dark:bg-teal-950 dark:text-teal-300",
  };
  const badgeCls =
    categoryColors[card.category] ||
    "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300";

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <div className="flex items-center justify-between gap-2">
        <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${badgeCls}`}>
          {card.category || "KPI"}
        </span>
        <span className="text-[11px] font-medium uppercase text-slate-400">
          {card.unit_type}
        </span>
      </div>
      <p className="mt-3 text-sm font-medium text-slate-600 dark:text-slate-300">
        {card.label}
      </p>
      <h3 className="mt-1 break-words text-2xl font-extrabold text-slate-900 dark:text-white">
        {card.formatted_value}
      </h3>
      {card.description && (
        <p className="mt-2 text-xs text-slate-400">{card.description}</p>
      )}
    </div>
  );
}

function KPIDashboard({
  datasets = [],
  selectedDatasetId: globalDatasetId = "",
  defaultUseLlm = false,
}) {
  const [manualDatasetId, setManualDatasetId] = useState("");
  const datasetId =
    manualDatasetId ||
    globalDatasetId ||
    (datasets[0]?.dataset_id || datasets[0]?.id || "");

  const [useAi, setUseAi] = useState(defaultUseLlm);
  const [report, setReport] = useState(null);
  const [mapping, setMapping] = useState({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  function handleDatasetChange(value) {
    setManualDatasetId(value);
    setReport(null);
    setMapping({});
    setError("");
    setMessage("");
  }

  function handleMappingChange(role, column) {
    setMapping((previous) => ({ ...previous, [role]: column }));
  }

  async function handleCalculateKPIs(overrideMapping = null) {
    if (!datasetId) {
      setError("Please select a dataset first.");
      return;
    }

    try {
      setLoading(true);
      setError("");
      setMessage("");

      const response = await getKpis(
        datasetId,
        overrideMapping ?? mapping,
        useAi
      );
      const kpiRep = response.kpi_report;
      setReport(kpiRep);

      // Populate UI dropdowns with confirmed/auto-detected semantic mapping
      if (kpiRep?.confirmed_semantic_mapping) {
        setMapping(kpiRep.confirmed_semantic_mapping);
      }
      setMessage(response.message || "KPI calculation completed successfully.");
    } catch (err) {
      setError(
        err.response?.data?.detail || "KPI calculation failed. Check the backend."
      );
    } finally {
      setLoading(false);
    }
  }

  const formattedKpis = report?.formatted_kpis || [];
  const generalMetrics = report?.general_kpis?.numerical_metrics || {};
  const uniqueCounts = report?.general_kpis?.unique_counts || {};
  const groupedMetrics = report?.grouped_metrics || [];
  const roles = Object.keys(report?.semantic_suggestions || {});

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-900 dark:text-white">
          Smart KPI Dashboard
        </h2>
        <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
          Automatically understands business columns across any unknown dataset and formats
          currency, percentage, volume, and general metrics cleanly.
        </p>
      </div>

      {/* Dataset & AI Semantic Mapping Controls */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5 space-y-4 dark:border-slate-800 dark:bg-slate-900">
        <div className="grid gap-4 md:grid-cols-[1fr_auto] md:items-end">
          <div>
            <label
              htmlFor="kpi-dataset"
              className="mb-2 block text-sm font-semibold text-slate-700 dark:text-slate-300"
            >
              Select Dataset
            </label>
            <select
              id="kpi-dataset"
              value={datasetId}
              onChange={(e) => handleDatasetChange(e.target.value)}
              className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-500 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            >
              <option value="">Choose a dataset</option>
              {datasets.map((d) => {
                const id = d.dataset_id || d.id;
                return (
                  <option key={id} value={id}>
                    {d.filename || d.name} ({d.rows} rows)
                  </option>
                );
              })}
            </select>
          </div>

          <button
            type="button"
            onClick={() => handleCalculateKPIs({})}
            disabled={loading || !datasetId}
            className="flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-6 py-3 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            {loading ? <LoaderCircle size={18} className="animate-spin" /> : <Play size={18} />}
            {loading ? "Calculating..." : "Calculate KPIs"}
          </button>
        </div>

        <label className="flex cursor-pointer items-center justify-between rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 dark:border-slate-800 dark:bg-slate-800/60">
          <div className="flex items-center gap-2.5">
            <BrainCircuit size={18} className="text-violet-600 dark:text-violet-400" />
            <div>
              <p className="text-sm font-semibold text-slate-800 dark:text-slate-100">
                Use Groq AI Semantic Understanding
              </p>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Uses Groq LLM to identify unfamiliar domain columns (auto-falls back to built-in rules if limit exceeded)
              </p>
            </div>
          </div>
          <input
            type="checkbox"
            checked={useAi}
            onChange={(e) => setUseAi(e.target.checked)}
            className="h-4 w-4 accent-indigo-600"
          />
        </label>
      </section>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300">
          <AlertCircle size={18} />
          <span>{error}</span>
        </div>
      )}

      {message && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-700 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-300">
          <div className="flex items-center gap-2 font-semibold">
            <CheckCircle2 size={18} />
            <span>{message}</span>
          </div>
          {report?.domain_summary && (
            <span className="rounded-full bg-white px-3 py-1 text-xs font-medium text-indigo-700 dark:bg-slate-900 dark:text-indigo-300">
              {report.domain_summary}
            </span>
          )}
        </div>
      )}

      {report?.ai_fallback_reason && (
        <div className="flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 p-3.5 text-xs text-amber-800 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-300">
          <ShieldCheck size={16} />
          <span>{report.ai_fallback_reason}</span>
        </div>
      )}

      {!loading && report && (
        <div className="space-y-6">
          {/* Overview */}
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between text-sm text-slate-500">
                <span>Total Records</span>
                <Database size={20} className="text-indigo-600" />
              </div>
              <h3 className="mt-2 text-2xl font-bold">{formatNumber(report.dataset_overview?.rows)}</h3>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between text-sm text-slate-500">
                <span>Total Columns</span>
                <Activity size={20} className="text-indigo-600" />
              </div>
              <h3 className="mt-2 text-2xl font-bold">{formatNumber(report.dataset_overview?.columns)}</h3>
            </div>
          </div>

          {/* Formatted Business KPIs */}
          <section className="rounded-2xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
            <div className="mb-5 flex items-center gap-2">
              <TrendingUp size={22} className="text-emerald-600" />
              <div>
                <h3 className="font-bold text-slate-900 dark:text-white">
                  Formatted Business & Domain KPIs
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Properly formatted metrics calculated from detected or confirmed column roles.
                </p>
              </div>
            </div>

            {formattedKpis.length === 0 ? (
              <p className="text-sm text-slate-500">No KPI cards generated for this dataset.</p>
            ) : (
              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
                {formattedKpis.map((card) => (
                  <FormattedKPICard key={card.key} card={card} />
                ))}
              </div>
            )}
          </section>

          {/* Grouped Breakdown if auto-detected */}
          {groupedMetrics.length > 0 && (
            <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
              <div className="border-b border-slate-200 p-5 dark:border-slate-800">
                <h3 className="font-bold text-slate-900 dark:text-white">
                  Category / Segment Breakdown
                </h3>
              </div>
              <div className="overflow-x-auto">
                <table className="min-w-full text-left text-sm">
                  <thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-slate-800">
                    <tr>
                      {Object.keys(groupedMetrics[0]).map((col) => (
                        <th key={col} className="px-4 py-3">{col}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {groupedMetrics.slice(0, 15).map((row, idx) => (
                      <tr key={idx}>
                        {Object.entries(row).map(([k, v]) => (
                          <td key={k} className="px-4 py-3">
                            {typeof v === "number" ? formatNumber(v) : String(v)}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {/* Semantic Role Mapping Editor */}
          {roles.length > 0 && (
            <section className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex items-center gap-2">
                  <Calculator size={20} className="text-indigo-600" />
                  <div>
                    <h3 className="font-bold text-slate-900 dark:text-white">
                      Customize Column Role Mapping
                    </h3>
                    <p className="text-xs text-slate-500">
                      Adjust auto-detected business meanings and recalculate if needed.
                    </p>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => handleCalculateKPIs(mapping)}
                  disabled={loading}
                  className="rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700"
                >
                  Recalculate with Mapping
                </button>
              </div>

              <div className="mt-4 grid gap-4 md:grid-cols-3">
                {roles.map((role) => (
                  <div key={role}>
                    <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-300">
                      {formatLabel(role)}
                    </label>
                    <select
                      value={mapping[role] || ""}
                      onChange={(e) => handleMappingChange(role, e.target.value)}
                      className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-800"
                    >
                      <option value="">Do not use</option>
                      {report.semantic_suggestions[role].map((col) => (
                        <option key={col} value={col}>{col}</option>
                      ))}
                    </select>
                  </div>
                ))}
              </div>
            </section>
          )}

          {/* General Numerical KPIs */}
          <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
            <div className="border-b border-slate-200 p-5 dark:border-slate-800">
              <h3 className="font-bold text-slate-900 dark:text-white">General Numerical KPIs</h3>
              <p className="mt-1 text-xs text-slate-500">
                Formatted statistics across all numerical columns in your dataset.
              </p>
            </div>
            {Object.keys(generalMetrics).length === 0 ? (
              <p className="p-5 text-sm text-slate-500">No numerical columns detected.</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="min-w-full text-left text-sm">
                  <thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-slate-800">
                    <tr>
                      <th className="px-4 py-3">Column</th>
                      <th className="px-4 py-3">Count</th>
                      <th className="px-4 py-3">Sum</th>
                      <th className="px-4 py-3">Mean</th>
                      <th className="px-4 py-3">Median</th>
                      <th className="px-4 py-3">Min</th>
                      <th className="px-4 py-3">Max</th>
                      <th className="px-4 py-3">Std Dev</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {Object.entries(generalMetrics).map(([col, vals]) => (
                      <tr key={col} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                        <td className="whitespace-nowrap px-4 py-3 font-semibold">{col}</td>
                        <td className="px-4 py-3">{formatNumber(vals.count)}</td>
                        <td className="px-4 py-3 font-medium">{formatNumber(vals.sum)}</td>
                        <td className="px-4 py-3">{formatNumber(vals.mean)}</td>
                        <td className="px-4 py-3">{formatNumber(vals.median)}</td>
                        <td className="px-4 py-3">{formatNumber(vals.minimum)}</td>
                        <td className="px-4 py-3">{formatNumber(vals.maximum)}</td>
                        <td className="px-4 py-3">{formatNumber(vals.standard_deviation)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            <div className="border-t border-slate-200 p-5 dark:border-slate-800">
              <h4 className="mb-3 text-xs font-semibold uppercase text-slate-500">
                Unique Values Per Column
              </h4>
              <div className="flex flex-wrap gap-2">
                {Object.entries(uniqueCounts).map(([col, cnt]) => (
                  <span
                    key={col}
                    className="rounded-lg bg-slate-100 px-3 py-1.5 text-xs text-slate-700 dark:bg-slate-800 dark:text-slate-300"
                  >
                    {col}: <strong>{formatNumber(cnt)}</strong>
                  </span>
                ))}
              </div>
            </div>
          </section>
        </div>
      )}

      {!loading && !report && !error && (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center dark:border-slate-700 dark:bg-slate-900">
          <BarChart3 size={42} className="mx-auto text-slate-300" />
          <h3 className="mt-4 font-semibold">No KPI Report Yet</h3>
          <p className="mt-2 text-sm text-slate-500">
            Select a dataset and click Calculate KPIs to begin.
          </p>
        </div>
      )}
    </div>
  );
}

export default KPIDashboard;
