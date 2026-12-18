import { useState } from "react";
import {
  AlertTriangle,
  BrainCircuit,
  CheckCircle2,
  Database,
  FileCheck,
  FileDown,
  LoaderCircle,
  ShieldCheck,
  Sparkles,
  Table2,
  Wand2,
} from "lucide-react";

import { cleanDataset, getExportUrl, previewDataset } from "../services/api";

function DataCleaning({
  datasets = [],
  selectedDatasetId: globalDatasetId = "",
  defaultUseLlm = false,
  onDatasetCleaned = () => {},
}) {
  const [manualDatasetId, setManualDatasetId] = useState("");
  const datasetId =
    manualDatasetId ||
    globalDatasetId ||
    (datasets[0]?.dataset_id || datasets[0]?.id || "");

  const [useAi, setUseAi] = useState(defaultUseLlm);
  const [handleOutliers, setHandleOutliers] = useState(true);
  const [loading, setLoading] = useState(false);
  const [cleaningResult, setCleaningResult] = useState(null);
  const [cleanedPreview, setCleanedPreview] = useState(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function handleCleanDataset() {
    if (!datasetId) {
      setError("Please select an uploaded dataset first.");
      return;
    }

    try {
      setLoading(true);
      setError("");
      setSuccess("");
      setCleaningResult(null);
      setCleanedPreview(null);

      const response = await cleanDataset(datasetId, {
        useAi,
        handleOutliers,
        outlierStrategy: handleOutliers ? "cap" : "none",
      });

      setCleaningResult(response.result);
      setSuccess(response.message || "Dataset cleaned and saved successfully.");
      onDatasetCleaned();

      // Load a 10-row preview of the newly cleaned dataset
      try {
        const prev = await previewDataset(datasetId, "cleaned", 10);
        setCleanedPreview(prev);
      } catch {
        // Non-blocking preview fetch
      }
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          "Dataset cleaning failed. Check the backend server."
      );
    } finally {
      setLoading(false);
    }
  }

  const report = cleaningResult?.cleaning_report || {};
  const missingEntries = Object.entries(cleaningResult?.remaining_missing_values || {});
  const missingFilledEntries = Object.entries(report.missing_values_filled || {});
  const outlierEntries = Object.entries(report.outliers_handled || {});
  const aiPlans = Object.entries(report.ai_cleaning_plan?.column_plans || {});

  const modeBadge =
    report.mode_used === "groq_ai"
      ? { label: "Groq AI Auto-Clean", cls: "bg-violet-100 text-violet-700 dark:bg-violet-950 dark:text-violet-300" }
      : report.mode_used === "default_fallback"
        ? { label: "Rule-Based Fallback (Limit/API Fallback)", cls: "bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300" }
        : { label: "Statistical Rule Engine", cls: "bg-teal-100 text-teal-700 dark:bg-teal-950 dark:text-teal-300" };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <div className="rounded-xl bg-teal-100 p-2 text-teal-700 dark:bg-teal-950 dark:text-teal-300">
              <Wand2 size={22} />
            </div>
            <h2 className="text-2xl font-bold text-slate-900 dark:text-white">
              Data Cleaning Studio
            </h2>
          </div>
          <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
            Dedicated automated cleaning module using your uploaded datasets. Normalize dirty values,
            impute nulls, cap outliers, and save a clean version for AI Analyst, KPIs & ML models.
          </p>
        </div>

        {datasetId && cleaningResult && (
          <a
            href={getExportUrl(datasetId, "csv")}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
          >
            <FileDown size={16} className="text-teal-600" />
            Download Cleaned CSV
          </a>
        )}
      </div>

      {/* Configuration Panel */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="grid gap-5 md:grid-cols-2">
          <div>
            <label className="mb-2 block text-sm font-semibold text-slate-700 dark:text-slate-300">
              Select Dataset to Clean
            </label>
            <select
              value={datasetId}
              onChange={(e) => {
                setManualDatasetId(e.target.value);
                setCleaningResult(null);
                setCleanedPreview(null);
                setError("");
                setSuccess("");
              }}
              disabled={loading}
              className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-500 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            >
              <option value="">Select an uploaded dataset</option>
              {datasets.map((d) => {
                const id = d.dataset_id || d.id;
                return (
                  <option key={id} value={id}>
                    {d.filename || d.name} ({d.rows} rows · {d.columns} cols{d.is_cleaned ? " · Cleaned" : ""})
                  </option>
                );
              })}
            </select>
          </div>

          <div className="flex flex-col justify-end gap-3">
            <label className="flex cursor-pointer items-center justify-between rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 dark:border-slate-700 dark:bg-slate-800/60">
              <div className="flex items-center gap-2.5">
                <BrainCircuit size={18} className="text-violet-600 dark:text-violet-400" />
                <div>
                  <p className="text-sm font-semibold text-slate-800 dark:text-slate-100">
                    Use Groq AI Auto-Cleaning
                  </p>
                  <p className="text-[11px] text-slate-500 dark:text-slate-400">
                    AI plans per-column fixes; auto-falls back to default rules if rate-limited
                  </p>
                </div>
              </div>
              <input
                type="checkbox"
                checked={useAi}
                onChange={(e) => setUseAi(e.target.checked)}
                disabled={loading}
                className="h-4 w-4 accent-indigo-600"
              />
            </label>
          </div>
        </div>

        <div className="mt-4 flex flex-wrap items-center justify-between gap-4">
          <label className="flex cursor-pointer items-center gap-2 text-sm text-slate-700 dark:text-slate-300">
            <input
              type="checkbox"
              checked={handleOutliers}
              onChange={(e) => setHandleOutliers(e.target.checked)}
              disabled={loading}
              className="h-4 w-4 accent-teal-600"
            />
            <span>Automatically cap extreme numeric outliers using IQR bounds (preserves row count)</span>
          </label>

          <button
            type="button"
            onClick={handleCleanDataset}
            disabled={loading || !datasetId}
            className="inline-flex items-center gap-2 rounded-xl bg-teal-600 px-6 py-3 text-sm font-semibold text-white shadow-sm hover:bg-teal-700 disabled:opacity-50"
          >
            {loading ? <LoaderCircle size={18} className="animate-spin" /> : <Sparkles size={18} />}
            {loading ? "Cleaning Dataset..." : "Run Automated Cleaning"}
          </button>
        </div>
      </section>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700 dark:border-red-900 dark:bg-red-950/50 dark:text-red-300">
          <AlertTriangle size={18} />
          <span>{error}</span>
        </div>
      )}

      {success && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/50 dark:text-emerald-200">
          <div className="flex items-center gap-2 font-semibold">
            <CheckCircle2 size={18} />
            <span>{success}</span>
          </div>
          <span className={`rounded-full px-3 py-1 text-xs font-bold ${modeBadge.cls}`}>
            {modeBadge.label}
          </span>
        </div>
      )}

      {report.fallback_reason && (
        <div className="flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs font-medium text-amber-800 dark:border-amber-900 dark:bg-amber-950/50 dark:text-amber-300">
          <ShieldCheck size={16} className="shrink-0" />
          <span>{report.fallback_reason}</span>
        </div>
      )}

      {cleaningResult && (
        <div className="space-y-6">
          {/* Before vs After Summary Cards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <Database size={20} className="text-indigo-600" />
              <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">Cleaned Shape</p>
              <h3 className="mt-1 text-2xl font-bold text-slate-900 dark:text-white">
                {Number(cleaningResult.cleaned_rows || 0).toLocaleString()} × {cleaningResult.cleaned_columns}
              </h3>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <Table2 size={20} className="text-amber-600" />
              <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">Duplicates Removed</p>
              <h3 className="mt-1 text-2xl font-bold text-slate-900 dark:text-white">
                {Number(report.duplicates_removed || 0).toLocaleString()}
              </h3>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <Sparkles size={20} className="text-teal-600" />
              <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">Missing Values Imputed</p>
              <h3 className="mt-1 text-2xl font-bold text-slate-900 dark:text-white">
                {missingFilledEntries.reduce((acc, [, v]) => acc + (v.count || 0), 0).toLocaleString()}
              </h3>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <FileCheck size={20} className="text-violet-600" />
              <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">Outliers Capped</p>
              <h3 className="mt-1 text-2xl font-bold text-slate-900 dark:text-white">
                {outlierEntries.reduce((acc, [, v]) => acc + (v.count || 0), 0).toLocaleString()}
              </h3>
            </div>
          </div>

          {/* Step-by-Step Cleaning Audit */}
          {Array.isArray(report.steps_summary) && report.steps_summary.length > 0 && (
            <div className="rounded-2xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
              <h3 className="font-bold text-slate-900 dark:text-white">
                Actions Performed
              </h3>
              <ul className="mt-3 list-disc space-y-1.5 pl-5 text-sm text-slate-700 dark:text-slate-300">
                {report.steps_summary.map((step, i) => (
                  <li key={i}>{step}</li>
                ))}
              </ul>
            </div>
          )}

          {/* Column-Level Imputation & Outlier Details */}
          {(missingFilledEntries.length > 0 || outlierEntries.length > 0 || aiPlans.length > 0) && (
            <div className="grid gap-6 lg:grid-cols-2">
              {missingFilledEntries.length > 0 && (
                <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
                  <div className="border-b border-slate-200 p-5 dark:border-slate-800">
                    <h4 className="font-bold text-slate-900 dark:text-white">Missing Value Imputation</h4>
                  </div>
                  <div className="overflow-x-auto">
                    <table className="min-w-full text-left text-xs">
                      <thead className="bg-slate-50 uppercase text-slate-500 dark:bg-slate-800">
                        <tr>
                          <th className="px-4 py-3">Column</th>
                          <th className="px-4 py-3">Filled</th>
                          <th className="px-4 py-3">Strategy</th>
                          <th className="px-4 py-3">Fill Value</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                        {missingFilledEntries.map(([col, info]) => (
                          <tr key={col}>
                            <td className="px-4 py-2.5 font-semibold">{col}</td>
                            <td className="px-4 py-2.5">{info.count}</td>
                            <td className="px-4 py-2.5">{info.strategy}</td>
                            <td className="px-4 py-2.5 font-mono">{String(info.fill_value)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {outlierEntries.length > 0 && (
                <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
                  <div className="border-b border-slate-200 p-5 dark:border-slate-800">
                    <h4 className="font-bold text-slate-900 dark:text-white">Outliers Capped (IQR Bounds)</h4>
                  </div>
                  <div className="overflow-x-auto">
                    <table className="min-w-full text-left text-xs">
                      <thead className="bg-slate-50 uppercase text-slate-500 dark:bg-slate-800">
                        <tr>
                          <th className="px-4 py-3">Column</th>
                          <th className="px-4 py-3">Outliers</th>
                          <th className="px-4 py-3">Lower Cap</th>
                          <th className="px-4 py-3">Upper Cap</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                        {outlierEntries.map(([col, info]) => (
                          <tr key={col}>
                            <td className="px-4 py-2.5 font-semibold">{col}</td>
                            <td className="px-4 py-2.5 text-amber-600 font-semibold">{info.count}</td>
                            <td className="px-4 py-2.5">{info.lower_bound}</td>
                            <td className="px-4 py-2.5">{info.upper_bound}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* Groq AI Column Reasoning */}
          {aiPlans.length > 0 && (
            <div className="overflow-hidden rounded-2xl border border-violet-200 bg-white dark:border-violet-900 dark:bg-slate-900">
              <div className="border-b border-violet-100 bg-violet-50/60 p-5 dark:border-violet-900 dark:bg-violet-950/30">
                <h4 className="font-bold text-violet-900 dark:text-violet-200">
                  Groq AI Per-Column Cleaning Plan
                </h4>
              </div>
              <div className="overflow-x-auto">
                <table className="min-w-full text-left text-xs">
                  <thead className="bg-slate-50 uppercase text-slate-500 dark:bg-slate-800">
                    <tr>
                      <th className="px-4 py-3">Column</th>
                      <th className="px-4 py-3">Imputation</th>
                      <th className="px-4 py-3">Outlier Action</th>
                      <th className="px-4 py-3">AI Reasoning</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {aiPlans.slice(0, 20).map(([col, plan]) => (
                      <tr key={col}>
                        <td className="px-4 py-2.5 font-semibold">{col}</td>
                        <td className="px-4 py-2.5">{plan.imputation}</td>
                        <td className="px-4 py-2.5">{plan.outlier_action}</td>
                        <td className="px-4 py-2.5 text-slate-600 dark:text-slate-300">{plan.reason}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Remaining Missing Values Verification */}
          {missingEntries.length > 0 && (
            <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <h4 className="mb-3 font-bold text-slate-900 dark:text-white">
                Post-Cleaning Missing Value Check
              </h4>
              <div className="flex flex-wrap gap-2">
                {missingEntries.map(([col, cnt]) => (
                  <span
                    key={col}
                    className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
                      Number(cnt) === 0
                        ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300"
                        : "bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300"
                    }`}
                  >
                    {col}: {cnt} missing
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Cleaned Dataset Sample Preview */}
          {cleanedPreview?.rows?.length > 0 && (
            <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
              <div className="border-b border-slate-200 p-5 dark:border-slate-800">
                <h4 className="font-bold text-slate-900 dark:text-white">
                  Cleaned Dataset Preview (First 10 Rows)
                </h4>
              </div>
              <div className="overflow-x-auto">
                <table className="min-w-full text-left text-xs">
                  <thead className="bg-slate-50 uppercase text-slate-500 dark:bg-slate-800">
                    <tr>
                      {cleanedPreview.columns.map((c) => (
                        <th key={c} className="whitespace-nowrap px-4 py-3">{c}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {cleanedPreview.rows.map((row, idx) => (
                      <tr key={idx}>
                        {cleanedPreview.columns.map((c) => (
                          <td key={c} className="whitespace-nowrap px-4 py-2 text-slate-700 dark:text-slate-300">
                            {row[c] === null || row[c] === undefined ? "—" : String(row[c])}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default DataCleaning;
