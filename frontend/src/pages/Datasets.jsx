import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertTriangle,
  CalendarDays,
  CheckCircle2,
  Database,
  Eye,
  FileDown,
  FileSpreadsheet,
  LoaderCircle,
  Plus,
  Table2,
  Trash2,
  Wand2,
} from "lucide-react";

import { deleteDataset, getExportUrl, previewDataset } from "../services/api";

function formatNumber(value) {
  return Number(value || 0).toLocaleString();
}

function formatPercentage(value) {
  return `${Number(value || 0).toFixed(2)}%`;
}

function formatDate(value) {
  if (!value) return "Date unavailable";
  return new Date(value).toLocaleString();
}

function getColumnProfiles(profile) {
  if (!profile) return [];
  return profile.column_profiles || profile.columns || [];
}

function DatasetProfile({ profile, profileLoading, profileError }) {
  if (profileLoading) {
    return (
      <div className="rounded-2xl border border-indigo-200 bg-white p-10 text-center dark:border-indigo-900 dark:bg-slate-900">
        <LoaderCircle size={32} className="mx-auto animate-spin text-indigo-600" />
        <h3 className="mt-4 font-semibold text-slate-800 dark:text-slate-100">
          Generating Dataset Profile
        </h3>
        <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
          Analyzing columns, missing values and data quality...
        </p>
      </div>
    );
  }

  if (profileError) {
    return (
      <div className="rounded-2xl border border-red-200 bg-red-50 p-6 dark:border-red-900 dark:bg-red-950/40">
        <div className="flex items-center gap-2 text-red-700 dark:text-red-300">
          <AlertTriangle size={20} />
          <h3 className="font-semibold">Profile generation failed</h3>
        </div>
        <p className="mt-3 text-sm text-red-600 dark:text-red-400">{profileError}</p>
      </div>
    );
  }

  if (!profile) {
    return (
      <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center dark:border-slate-700 dark:bg-slate-900">
        <Eye size={32} className="mx-auto text-slate-300" />
        <h3 className="mt-4 font-semibold text-slate-800 dark:text-slate-200">
          No Dataset Selected
        </h3>
        <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
          Select a dataset above to inspect its schema, quality metrics, and preview rows.
        </p>
      </div>
    );
  }

  const overview = profile.dataset_overview || {};
  const quality = profile.data_quality || {};
  const columnProfiles = getColumnProfiles(profile);

  return (
    <div className="space-y-6">
      <section className="flex items-center gap-2">
        <CheckCircle2 size={22} className="text-emerald-600" />
        <h3 className="text-xl font-bold text-slate-900 dark:text-white">
          Dataset Profile & Data Quality
        </h3>
      </section>

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <p className="text-sm text-slate-500 dark:text-slate-400">Total Rows</p>
          <h3 className="mt-2 text-2xl font-bold text-slate-900 dark:text-white">
            {formatNumber(overview.total_rows)}
          </h3>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <p className="text-sm text-slate-500 dark:text-slate-400">Total Columns</p>
          <h3 className="mt-2 text-2xl font-bold text-slate-900 dark:text-white">
            {formatNumber(overview.total_columns)}
          </h3>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <p className="text-sm text-slate-500 dark:text-slate-400">Missing Values</p>
          <h3 className="mt-2 text-2xl font-bold text-amber-600">
            {formatNumber(quality.total_missing_values)} ({formatPercentage(quality.missing_percentage)})
          </h3>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <p className="text-sm text-slate-500 dark:text-slate-400">Duplicate Rows</p>
          <h3 className="mt-2 text-2xl font-bold text-red-600">
            {formatNumber(quality.duplicate_rows)} ({formatPercentage(quality.duplicate_percentage)})
          </h3>
        </div>
      </section>

      <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
        <div className="border-b border-slate-200 p-5 dark:border-slate-800">
          <h4 className="font-bold text-slate-900 dark:text-white">Column-Level Profiling</h4>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Data types, missing values, unique counts, and sample records.
          </p>
        </div>

        {columnProfiles.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">
            No column profile information returned.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-slate-800">
                <tr>
                  <th className="px-5 py-4">Column Name</th>
                  <th className="px-5 py-4">Data Type</th>
                  <th className="px-5 py-4">Non-Null</th>
                  <th className="px-5 py-4">Missing</th>
                  <th className="px-5 py-4">Missing %</th>
                  <th className="px-5 py-4">Unique</th>
                  <th className="px-5 py-4">Sample Values</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {columnProfiles.map((column, index) => (
                  <tr key={column.column_name || index} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                    <td className="whitespace-nowrap px-5 py-4 font-medium text-slate-800 dark:text-white">
                      {column.column_name || "Unknown"}
                    </td>
                    <td className="whitespace-nowrap px-5 py-4 text-slate-600 dark:text-slate-300">
                      {column.data_type || "Unknown"}
                    </td>
                    <td className="px-5 py-4 text-slate-600 dark:text-slate-300">
                      {formatNumber(column.non_null_count)}
                    </td>
                    <td className="px-5 py-4 text-slate-600 dark:text-slate-300">
                      {formatNumber(column.missing_count)}
                    </td>
                    <td className="px-5 py-4 text-slate-600 dark:text-slate-300">
                      {formatPercentage(column.missing_percentage)}
                    </td>
                    <td className="px-5 py-4 text-slate-600 dark:text-slate-300">
                      {formatNumber(column.unique_values)}
                    </td>
                    <td className="min-w-48 px-5 py-4 text-xs text-slate-500 dark:text-slate-400">
                      {Array.isArray(column.sample_values)
                        ? column.sample_values.map((v) => (v === null ? "null" : String(v))).join(", ")
                        : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}

function Datasets({
  datasets,
  loading,
  onUploadClick,
  uploading,
  selectedDatasetId,
  onSelectDataset,
  onDatasetsChanged = () => {},
  profile,
  profileLoading,
  profileError,
}) {
  const navigate = useNavigate();
  const [previewData, setPreviewData] = useState(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [deletingId, setDeletingId] = useState("");
  const [actionError, setActionError] = useState("");

  async function handlePreview(datasetId, version = "active") {
    try {
      setPreviewLoading(true);
      setActionError("");
      const data = await previewDataset(datasetId, version, 20);
      setPreviewData(data);
    } catch (err) {
      setActionError(err.response?.data?.detail || "Could not load data preview.");
    } finally {
      setPreviewLoading(false);
    }
  }

  async function handleDelete(datasetId, name) {
    if (!window.confirm(`Permanently delete "${name}" and all its cleaned files, charts, models, and history?`)) {
      return;
    }
    try {
      setDeletingId(datasetId);
      setActionError("");
      await deleteDataset(datasetId);
      if (selectedDatasetId === datasetId) {
        onSelectDataset("");
        setPreviewData(null);
      }
      await onDatasetsChanged();
    } catch (err) {
      setActionError(err.response?.data?.detail || "Failed to delete dataset.");
    } finally {
      setDeletingId("");
    }
  }

  return (
    <div className="space-y-6">
      {/* Page heading */}
      <section className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-2xl font-bold text-slate-900 dark:text-white">
            Dataset Management & Storage
          </h2>
          <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
            Upload, retrieve, preview, profile, export, or delete your stored datasets.
            Use the separate Data Cleaning Studio to clean any dataset.
          </p>
        </div>

        <div className="flex flex-wrap gap-3">
          {selectedDatasetId && (
            <button
              type="button"
              onClick={() => navigate("/cleaning")}
              className="flex items-center gap-2 rounded-xl border border-teal-200 bg-teal-50 px-4 py-3 text-sm font-semibold text-teal-700 hover:bg-teal-100 dark:border-teal-800 dark:bg-teal-950/60 dark:text-teal-300"
            >
              <Wand2 size={17} />
              Clean Selected Dataset →
            </button>
          )}
          <button
            type="button"
            onClick={onUploadClick}
            disabled={uploading}
            className="flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            {uploading ? <LoaderCircle size={18} className="animate-spin" /> : <Plus size={18} />}
            {uploading ? "Uploading..." : "Add Dataset"}
          </button>
        </div>
      </section>

      {actionError && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300">
          {actionError}
        </div>
      )}

      {/* Dataset statistics */}
      <section className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <Database className="text-indigo-600" size={24} />
          <p className="mt-4 text-sm text-slate-500 dark:text-slate-400">Stored Datasets</p>
          <h3 className="mt-1 text-3xl font-bold">{datasets.length}</h3>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <Table2 className="text-emerald-600" size={24} />
          <p className="mt-4 text-sm text-slate-500 dark:text-slate-400">Total Stored Rows</p>
          <h3 className="mt-1 text-3xl font-bold">
            {formatNumber(datasets.reduce((total, d) => total + (d.rows || 0), 0))}
          </h3>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <FileSpreadsheet className="text-amber-600" size={24} />
          <p className="mt-4 text-sm text-slate-500 dark:text-slate-400">Cleaned Datasets</p>
          <h3 className="mt-1 text-3xl font-bold">
            {datasets.filter((d) => d.is_cleaned).length}
          </h3>
        </div>
      </section>

      {/* Dataset list */}
      <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
        <div className="border-b border-slate-200 p-5 dark:border-slate-800">
          <h3 className="font-bold text-slate-900 dark:text-white">Your Stored Datasets</h3>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Select a dataset to view its profile, preview rows, export reports, or delete it.
          </p>
        </div>

        {loading ? (
          <div className="flex items-center justify-center gap-3 p-12 text-sm text-slate-500">
            <LoaderCircle size={20} className="animate-spin" />
            Loading datasets...
          </div>
        ) : datasets.length === 0 ? (
          <div className="p-12 text-center">
            <Database size={38} className="mx-auto text-slate-300" />
            <h3 className="mt-4 font-semibold">No datasets found</h3>
            <p className="mt-2 text-sm text-slate-500">Upload a CSV or Excel dataset to get started.</p>
          </div>
        ) : (
          <div className="divide-y divide-slate-100 dark:divide-slate-800">
            {datasets.map((dataset) => {
              const selected = selectedDatasetId === dataset.id;
              return (
                <div
                  key={dataset.id}
                  className={`flex flex-col justify-between gap-4 p-5 sm:flex-row sm:items-center ${
                    selected
                      ? "bg-indigo-50/60 dark:bg-indigo-950/30"
                      : "bg-white dark:bg-slate-900"
                  }`}
                >
                  <div className="flex min-w-0 items-center gap-3">
                    <div className="rounded-xl bg-indigo-50 p-3 text-indigo-600 dark:bg-indigo-950 dark:text-indigo-400">
                      <FileSpreadsheet size={22} />
                    </div>

                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <p className="truncate text-sm font-semibold text-slate-900 dark:text-white">
                          {dataset.name}
                        </p>
                        {dataset.is_cleaned && (
                          <span className="rounded-full bg-teal-100 px-2 py-0.5 text-[10px] font-bold text-teal-700 dark:bg-teal-950 dark:text-teal-300">
                            CLEANED
                          </span>
                        )}
                      </div>
                      <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                        {dataset.type} · {formatNumber(dataset.rows)} rows · {dataset.columns} columns
                      </p>
                      <p className="mt-1 flex items-center gap-1 text-xs text-slate-400">
                        <CalendarDays size={13} />
                        {formatDate(dataset.created_at)}
                      </p>
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() => handlePreview(dataset.id)}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                    >
                      <Table2 size={14} />
                      Preview
                    </button>

                    <a
                      href={getExportUrl(dataset.id, "pdf")}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                    >
                      <FileDown size={14} className="text-indigo-600" />
                      PDF
                    </a>

                    <button
                      type="button"
                      onClick={() => onSelectDataset(dataset.id)}
                      className={`flex items-center justify-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold ${
                        selected
                          ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300"
                          : "bg-indigo-600 text-white hover:bg-indigo-700"
                      }`}
                    >
                      {selected ? <CheckCircle2 size={15} /> : <Eye size={15} />}
                      {selected ? "Selected" : "Profile"}
                    </button>

                    <button
                      type="button"
                      onClick={() => handleDelete(dataset.id, dataset.name)}
                      disabled={deletingId === dataset.id}
                      className="rounded-lg p-2 text-slate-400 hover:bg-red-50 hover:text-red-600 disabled:opacity-50 dark:hover:bg-red-950/50"
                      title="Delete dataset permanently"
                    >
                      {deletingId === dataset.id ? (
                        <LoaderCircle size={16} className="animate-spin" />
                      ) : (
                        <Trash2 size={16} />
                      )}
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>

      {/* Data Preview Table */}
      {(previewLoading || previewData) && (
        <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 p-5 dark:border-slate-800">
            <div>
              <h4 className="font-bold text-slate-900 dark:text-white">
                Data Preview: {previewData?.filename}
              </h4>
              <p className="text-xs text-slate-500">
                Showing {previewData?.rows?.length || 0} of {previewData?.total_rows || 0} rows ({previewData?.version_loaded} version)
              </p>
            </div>
            {previewData?.has_cleaned_version && (
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => handlePreview(previewData.dataset_id, "raw")}
                  className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
                    previewData.version_loaded === "raw"
                      ? "bg-indigo-600 text-white"
                      : "border border-slate-200 text-slate-600 dark:border-slate-700 dark:text-slate-300"
                  }`}
                >
                  Raw Data
                </button>
                <button
                  type="button"
                  onClick={() => handlePreview(previewData.dataset_id, "cleaned")}
                  className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
                    previewData.version_loaded === "cleaned"
                      ? "bg-teal-600 text-white"
                      : "border border-slate-200 text-slate-600 dark:border-slate-700 dark:text-slate-300"
                  }`}
                >
                  Cleaned Data
                </button>
              </div>
            )}
          </div>

          {previewLoading ? (
            <div className="p-8 text-center">
              <LoaderCircle size={24} className="mx-auto animate-spin text-indigo-600" />
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full text-left text-xs">
                <thead className="bg-slate-50 uppercase text-slate-500 dark:bg-slate-800">
                  <tr>
                    {(previewData?.columns || []).map((c) => (
                      <th key={c} className="whitespace-nowrap px-4 py-3">{c}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {(previewData?.rows || []).map((r, i) => (
                    <tr key={i}>
                      {previewData.columns.map((c) => (
                        <td key={c} className="whitespace-nowrap px-4 py-2 text-slate-700 dark:text-slate-300">
                          {r[c] === null || r[c] === undefined ? "—" : String(r[c])}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {/* Selected dataset profile */}
      <DatasetProfile
        profile={profile}
        profileLoading={profileLoading}
        profileError={profileError}
      />
    </div>
  );
}

export default Datasets;
