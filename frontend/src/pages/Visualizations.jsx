import { useState } from "react";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  CalendarDays,
  CheckCircle2,
  Database,
  FileDown,
  Image,
  Layers,
  LoaderCircle,
  Maximize2,
  Play,
  X,
} from "lucide-react";

import InteractiveChart from "../components/InteractiveChart";
import {
  getEda,
  getEdaChartUrl,
  getExportUrl,
} from "../services/api";

function numberFormat(value) {
  return Number(value || 0).toLocaleString();
}

function formatTitle(value) {
  return String(value)
    .replace(/\.png$/i, "")
    .replace(/[_-]+/g, " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function StatCard({ title, value, icon: Icon }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
      <Icon size={23} className="text-indigo-600 dark:text-indigo-400" />
      <p className="mt-3 text-sm text-slate-500 dark:text-slate-400">{title}</p>
      <h3 className="mt-1 text-2xl font-bold text-slate-900 dark:text-white">
        {value}
      </h3>
    </div>
  );
}

function ColumnTypeCard({ title, columns, color }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
      <h4 className={`font-semibold ${color}`}>{title}</h4>

      {columns.length === 0 ? (
        <p className="mt-3 text-sm text-slate-400 dark:text-slate-500">
          No columns detected.
        </p>
      ) : (
        <div className="mt-3 flex flex-wrap gap-2">
          {columns.map((column) => (
            <span
              key={column}
              className="rounded-lg bg-slate-100 px-3 py-1.5 text-xs text-slate-700 dark:bg-slate-800 dark:text-slate-200"
            >
              {column}
            </span>
          ))}
        </div>
      )}

      <p className="mt-4 text-xs text-slate-500 dark:text-slate-400">
        {columns.length} columns detected
      </p>
    </div>
  );
}

function NumericalAnalysis({ analysis }) {
  const entries = Object.entries(analysis || {});

  return (
    <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
      <div className="border-b border-slate-200 p-5 dark:border-slate-800">
        <h3 className="font-bold text-slate-900 dark:text-white">
          Numerical Analysis
        </h3>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Statistical summary and IQR-based potential outlier counts.
        </p>
      </div>

      {entries.length === 0 ? (
        <p className="p-5 text-sm text-slate-500 dark:text-slate-400">
          No numerical columns were detected.
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-slate-800 dark:text-slate-400">
              <tr>
                <th className="px-4 py-3">Column</th>
                <th className="px-4 py-3">Mean</th>
                <th className="px-4 py-3">Median</th>
                <th className="px-4 py-3">Std Dev</th>
                <th className="px-4 py-3">Minimum</th>
                <th className="px-4 py-3">Maximum</th>
                <th className="px-4 py-3">Outliers</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {entries.map(([column, details]) => (
                <tr key={column} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                  <td className="whitespace-nowrap px-4 py-3 font-semibold text-slate-800 dark:text-white">
                    {column}
                  </td>
                  <td className="px-4 py-3 text-slate-700 dark:text-slate-300">
                    {numberFormat(details.mean)}
                  </td>
                  <td className="px-4 py-3 text-slate-700 dark:text-slate-300">
                    {numberFormat(details.median)}
                  </td>
                  <td className="px-4 py-3 text-slate-700 dark:text-slate-300">
                    {numberFormat(details.standard_deviation)}
                  </td>
                  <td className="px-4 py-3 text-slate-700 dark:text-slate-300">
                    {numberFormat(details.minimum)}
                  </td>
                  <td className="px-4 py-3 text-slate-700 dark:text-slate-300">
                    {numberFormat(details.maximum)}
                  </td>
                  <td className="px-4 py-3 font-semibold text-amber-600 dark:text-amber-400">
                    {numberFormat(details.potential_outliers)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

function CategoricalAnalysis({ analysis }) {
  const entries = Object.entries(analysis || {});

  return (
    <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
      <div className="border-b border-slate-200 p-5 dark:border-slate-800">
        <h3 className="font-bold text-slate-900 dark:text-white">
          Categorical Analysis
        </h3>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Unique values and most frequent categories.
        </p>
      </div>

      {entries.length === 0 ? (
        <p className="p-5 text-sm text-slate-500 dark:text-slate-400">
          No categorical columns were detected.
        </p>
      ) : (
        <div className="divide-y divide-slate-100 dark:divide-slate-800">
          {entries.map(([column, details]) => (
            <div key={column} className="p-5">
              <div className="flex flex-wrap justify-between gap-2">
                <h4 className="font-semibold text-slate-800 dark:text-white">
                  {column}
                </h4>
                <span className="text-xs text-slate-500 dark:text-slate-400">
                  {numberFormat(details.unique_values)} unique values
                </span>
              </div>

              <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">
                Most frequent:{" "}
                <span className="font-semibold text-indigo-700 dark:text-indigo-400">
                  {details.most_frequent_value ?? "Not available"}
                </span>
              </p>

              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                Frequency: {numberFormat(details.most_frequent_count)}
              </p>

              <div className="mt-3 flex flex-wrap gap-2">
                {Object.entries(details.top_10_values || {}).map(([value, count]) => (
                  <span
                    key={value}
                    className="rounded-lg bg-slate-100 px-3 py-1.5 text-xs text-slate-700 dark:bg-slate-800 dark:text-slate-200"
                  >
                    {value}: {numberFormat(count)}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}

function EDAResults({ datasetId, report, onZoomChart = () => {} }) {
  if (!report) return null;

  const overview = report.dataset_overview || {};
  const detected = report.detected_columns || {};
  const numerical = report.numerical_analysis || {};
  const categorical = report.categorical_analysis || {};
  const correlation = report.correlation_analysis;
  const charts = report.generated_charts || [];

  return (
    <div className="space-y-6">
      {/* Overview */}
      <section>
        <div className="mb-3 flex items-center gap-2">
          <CheckCircle2 size={21} className="text-emerald-600" />
          <h3 className="text-lg font-bold text-slate-900 dark:text-white">
            EDA Results
          </h3>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <StatCard title="Total Rows" value={numberFormat(overview.rows)} icon={Database} />
          <StatCard title="Total Columns" value={numberFormat(overview.columns)} icon={Layers} />
          <StatCard
            title="Numerical Columns"
            value={numberFormat(detected.numerical?.length)}
            icon={Activity}
          />
          <StatCard title="Generated Charts" value={numberFormat(charts.length)} icon={BarChart3} />
        </div>
      </section>

      {/* Column detection */}
      <section className="space-y-3">
        <h3 className="font-bold text-slate-900 dark:text-white">
          Automatic Column Detection
        </h3>

        <div className="grid gap-4 lg:grid-cols-3">
          <ColumnTypeCard
            title="Numerical Columns"
            columns={detected.numerical || []}
            color="text-indigo-700 dark:text-indigo-400"
          />
          <ColumnTypeCard
            title="Categorical Columns"
            columns={detected.categorical || []}
            color="text-emerald-700 dark:text-emerald-400"
          />
          <ColumnTypeCard
            title="Datetime Columns"
            columns={detected.datetime || []}
            color="text-amber-700 dark:text-amber-400"
          />
        </div>
      </section>

      <NumericalAnalysis analysis={numerical} />

      <CategoricalAnalysis analysis={categorical} />

      {/* Correlation analysis */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
        <h3 className="font-bold text-slate-900 dark:text-white">
          Correlation Analysis
        </h3>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Correlation coefficients between detected numerical columns.
        </p>

        {!correlation ? (
          <p className="mt-4 text-sm text-slate-500 dark:text-slate-400">
            At least two numerical columns are required for correlation analysis.
          </p>
        ) : (
          <div className="mt-4 overflow-x-auto">
            <table className="min-w-full text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                <tr>
                  <th className="px-4 py-3">Column</th>
                  {Object.keys(correlation).map((column) => (
                    <th key={column} className="px-4 py-3">{column}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {Object.entries(correlation).map(([rowName, values]) => (
                  <tr key={rowName} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                    <td className="whitespace-nowrap px-4 py-3 font-semibold text-slate-800 dark:text-white">
                      {rowName}
                    </td>
                    {Object.keys(correlation).map((column) => (
                      <td key={column} className="px-4 py-3 text-slate-700 dark:text-slate-300">
                        {values[column] === null || values[column] === undefined
                          ? "—"
                          : Number(values[column]).toFixed(2)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Generated charts */}
      <section>
        <div className="mb-4 flex items-center gap-2">
          <Image size={21} className="text-indigo-600 dark:text-indigo-400" />
          <div>
            <h3 className="font-bold text-slate-900 dark:text-white">
              Generated Visualizations
            </h3>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
              High-resolution charts generated by the Python EDA engine.
            </p>
          </div>
        </div>

        {charts.length === 0 ? (
          <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400">
            No charts were generated for this dataset.
          </div>
        ) : (
          <div className="grid gap-5 lg:grid-cols-2">
            {charts.map((chartPath, index) => {
              const filename = String(chartPath).split(/[\\/]/).pop();
              const imageUrl = getEdaChartUrl(datasetId, chartPath);

              return (
                <div
                  key={`${filename}-${index}`}
                  className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900"
                >
                  <div className="flex items-center justify-between gap-2 border-b border-slate-200 p-4 dark:border-slate-800">
                    <h4 className="font-semibold text-slate-800 dark:text-white">
                      {formatTitle(filename)}
                    </h4>

                    <div className="flex items-center gap-2">
                      <a
                        href={imageUrl}
                        download={filename}
                        className="rounded-lg border border-slate-200 p-1.5 text-slate-500 hover:bg-slate-50 hover:text-indigo-600 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
                        title="Download PNG"
                      >
                        <FileDown size={15} />
                      </a>
                      <button
                        type="button"
                        onClick={() =>
                          onZoomChart({
                            title: formatTitle(filename),
                            url: imageUrl,
                          })
                        }
                        className="rounded-lg border border-slate-200 p-1.5 text-slate-500 hover:bg-slate-50 hover:text-indigo-600 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
                        title="Expand chart"
                      >
                        <Maximize2 size={15} />
                      </button>
                    </div>
                  </div>

                  {/* Keep a clean white inner canvas so Matplotlib labels stay razor sharp in dark mode */}
                  <div className="p-3 dark:bg-slate-950/60">
                    <div className="flex min-h-48 items-center justify-center rounded-xl bg-white p-2 shadow-inner">
                      <img
                        src={imageUrl}
                        alt={formatTitle(filename)}
                        loading="lazy"
                        onClick={() =>
                          onZoomChart({
                            title: formatTitle(filename),
                            url: imageUrl,
                          })
                        }
                        className="h-auto max-h-[420px] w-full cursor-zoom-in object-contain"
                      />
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}

function EDAResultsWithZoom({ datasetId, report }) {
  const [zoomedChart, setZoomedChart] = useState(null);
  return (
    <>
      <EDAResults datasetId={datasetId} report={report} onZoomChart={setZoomedChart} />
      {zoomedChart && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm"
          onClick={() => setZoomedChart(null)}
        >
          <div
            className="max-h-[90vh] w-full max-w-4xl overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl dark:border-slate-800 dark:bg-slate-900"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3 dark:border-slate-800">
              <h4 className="font-bold text-slate-900 dark:text-white">{zoomedChart.title}</h4>
              <button
                type="button"
                onClick={() => setZoomedChart(null)}
                className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
              >
                <X size={18} />
              </button>
            </div>
            <div className="bg-slate-50 p-4 text-center dark:bg-slate-950">
              <img
                src={zoomedChart.url}
                alt={zoomedChart.title}
                className="mx-auto max-h-[75vh] w-auto rounded-xl bg-white p-2 object-contain"
              />
            </div>
          </div>
        </div>
      )}
    </>
  );
}

function Visualizations({
  datasets = [],
  selectedDatasetId = "",
}) {
  const [manualDatasetId, setManualDatasetId] = useState("");
  const datasetId =
    manualDatasetId ||
    selectedDatasetId ||
    (datasets[0]?.dataset_id || datasets[0]?.id || "");

  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  function handleDatasetChange(value) {
    setManualDatasetId(value);
    setReport(null);
    setError("");
    setMessage("");
  }

  async function handleRunEDA() {
    if (!datasetId) {
      setError("Please select a dataset first.");
      return;
    }

    try {
      setLoading(true);
      setError("");
      setMessage("");
      setReport(null);

      const response = await getEda(datasetId);
      setReport(response.eda_report);
      setMessage(response.message || "EDA completed successfully.");
    } catch (err) {
      setError(
        err.response?.data?.detail || "EDA failed. Check the backend terminal."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <section className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900 dark:text-white">
            Exploratory Data Analysis & Visualizations
          </h2>
          <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
            Explore interactive charts, distributions, column types, statistical patterns, and correlations.
          </p>
        </div>

        {datasetId && (
          <div className="flex flex-wrap gap-2">
            <a
              href={getExportUrl(datasetId, "pdf")}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
            >
              <FileDown size={15} className="text-indigo-600 dark:text-indigo-400" />
              Export PDF
            </a>
            <a
              href={getExportUrl(datasetId, "excel")}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
            >
              <FileDown size={15} className="text-emerald-600 dark:text-emerald-400" />
              Export Excel
            </a>
            <a
              href={getExportUrl(datasetId, "csv")}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
            >
              <FileDown size={15} className="text-slate-600 dark:text-slate-300" />
              CSV
            </a>
          </div>
        )}
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
        <div className="grid gap-4 md:grid-cols-[1fr_auto] md:items-end">
          <div>
            <label
              htmlFor="eda-dataset"
              className="mb-2 block text-sm font-semibold text-slate-700 dark:text-slate-300"
            >
              Select Dataset
            </label>
            <select
              id="eda-dataset"
              value={datasetId}
              onChange={(event) => handleDatasetChange(event.target.value)}
              className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm text-slate-900 outline-none focus:border-indigo-500 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            >
              <option value="">Choose a dataset</option>
              {datasets.map((dataset) => (
                <option key={dataset.id} value={dataset.id}>
                  {dataset.name} ({dataset.rows} rows)
                </option>
              ))}
            </select>
          </div>

          <button
            type="button"
            onClick={handleRunEDA}
            disabled={loading || !datasetId}
            className="flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? <LoaderCircle size={18} className="animate-spin" /> : <Play size={18} />}
            {loading ? "Analyzing..." : "Run Full EDA"}
          </button>
        </div>

        <p className="mt-3 flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
          <CalendarDays size={14} />
          EDA uses the cleaned dataset when available.
        </p>
      </section>

      <InteractiveChart datasetId={datasetId} />

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 p-4 dark:border-red-900 dark:bg-red-950/40">
          <div className="flex items-center gap-2 font-semibold text-red-700 dark:text-red-300">
            <AlertTriangle size={18} />
            EDA Failed
          </div>
          <p className="mt-2 text-sm text-red-600 dark:text-red-400">{error}</p>
        </div>
      )}

      {message && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 dark:border-emerald-900 dark:bg-emerald-950/40">
          <div className="flex items-center gap-2 font-semibold text-emerald-700 dark:text-emerald-300">
            <CheckCircle2 size={18} />
            {message}
          </div>
        </div>
      )}

      {loading && (
        <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center dark:border-slate-800 dark:bg-slate-900">
          <LoaderCircle size={34} className="mx-auto animate-spin text-indigo-600" />
          <h3 className="mt-4 font-semibold text-slate-800 dark:text-white">
            Running Exploratory Data Analysis
          </h3>
          <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
            Detecting columns, calculating statistics and generating charts...
          </p>
        </div>
      )}

      {!loading && report && <EDAResultsWithZoom datasetId={datasetId} report={report} />}

      {!loading && !report && !error && (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center dark:border-slate-700 dark:bg-slate-900">
          <BarChart3 size={42} className="mx-auto text-slate-300 dark:text-slate-600" />
          <h3 className="mt-4 font-semibold text-slate-800 dark:text-white">
            No EDA Report Yet
          </h3>
          <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
            Select a dataset and click Run Full EDA to explore your data.
          </p>
        </div>
      )}
    </div>
  );
}

export default Visualizations;
