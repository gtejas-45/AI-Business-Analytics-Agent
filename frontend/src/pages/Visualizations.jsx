
import { useState } from "react";

import {
  Activity,
  BarChart3,
  Database,
  LoaderCircle,
  Play,
  AlertTriangle,
  CheckCircle2,
  Layers,
  CalendarDays,
  Image,
  FileDown,
  Maximize2,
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
    .replace(/\b\w/g, letter => letter.toUpperCase());

}


function StatCard({ title, value, icon: Icon }) {

  return (

    <div className="rounded-2xl border border-slate-200 bg-white p-5">

      <Icon size={23} className="text-indigo-600" />

      <p className="mt-3 text-sm text-slate-500">
        {title}
      </p>

      <h3 className="mt-1 text-2xl font-bold text-slate-900">
        {value}
      </h3>

    </div>

  );

}


function ColumnTypeCard({ title, columns, color }) {

  return (

    <div className="rounded-2xl border border-slate-200 bg-white p-5">

      <h4 className={`font-semibold ${color}`}>
        {title}
      </h4>

      {columns.length === 0 ? (

        <p className="mt-3 text-sm text-slate-400">
          No columns detected.
        </p>

      ) : (

        <div className="mt-3 flex flex-wrap gap-2">

          {columns.map(column => (

            <span
              key={column}
              className="rounded-lg bg-slate-100 px-3 py-1.5 text-xs text-slate-700"
            >
              {column}
            </span>

          ))}

        </div>

      )}

      <p className="mt-4 text-xs text-slate-500">
        {columns.length} columns detected
      </p>

    </div>

  );

}


function NumericalAnalysis({ analysis }) {

  const entries = Object.entries(analysis || {});

  return (

    <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white">

      <div className="border-b border-slate-200 p-5">

        <h3 className="font-bold text-slate-900">
          Numerical Analysis
        </h3>

        <p className="mt-1 text-sm text-slate-500">
          Statistical summary and IQR-based potential outlier counts.
        </p>

      </div>

      {entries.length === 0 ? (

        <p className="p-5 text-sm text-slate-500">
          No numerical columns were detected.
        </p>

      ) : (

        <div className="overflow-x-auto">

          <table className="min-w-full text-left text-sm">

            <thead className="bg-slate-50 text-xs uppercase text-slate-500">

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

            <tbody className="divide-y divide-slate-100">

              {entries.map(([column, details]) => (

                <tr key={column} className="hover:bg-slate-50">

                  <td className="whitespace-nowrap px-4 py-3 font-semibold text-slate-800">
                    {column}
                  </td>

                  <td className="px-4 py-3">
                    {numberFormat(details.mean)}
                  </td>

                  <td className="px-4 py-3">
                    {numberFormat(details.median)}
                  </td>

                  <td className="px-4 py-3">
                    {numberFormat(details.standard_deviation)}
                  </td>

                  <td className="px-4 py-3">
                    {numberFormat(details.minimum)}
                  </td>

                  <td className="px-4 py-3">
                    {numberFormat(details.maximum)}
                  </td>

                  <td className="px-4 py-3 font-semibold text-amber-600">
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

    <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white">

      <div className="border-b border-slate-200 p-5">

        <h3 className="font-bold text-slate-900">
          Categorical Analysis
        </h3>

        <p className="mt-1 text-sm text-slate-500">
          Unique values and most frequent categories.
        </p>

      </div>

      {entries.length === 0 ? (

        <p className="p-5 text-sm text-slate-500">
          No categorical columns were detected.
        </p>

      ) : (

        <div className="divide-y divide-slate-100">

          {entries.map(([column, details]) => (

            <div key={column} className="p-5">

              <div className="flex flex-wrap justify-between gap-2">

                <h4 className="font-semibold text-slate-800">
                  {column}
                </h4>

                <span className="text-xs text-slate-500">
                  {numberFormat(details.unique_values)} unique values
                </span>

              </div>

              <p className="mt-2 text-sm text-slate-600">
                Most frequent:{" "}
                <span className="font-semibold text-indigo-700">
                  {details.most_frequent_value ?? "Not available"}
                </span>
              </p>

              <p className="mt-1 text-xs text-slate-500">
                Frequency: {numberFormat(details.most_frequent_count)}
              </p>

              <div className="mt-3 flex flex-wrap gap-2">

                {Object.entries(details.top_10_values || {}).map(
                  ([value, count]) => (

                    <span
                      key={value}
                      className="rounded-lg bg-slate-100 px-3 py-1.5 text-xs text-slate-700"
                    >
                      {value}: {numberFormat(count)}
                    </span>

                  )
                )}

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

          <CheckCircle2
            size={21}
            className="text-emerald-600"
          />

          <h3 className="text-lg font-bold text-slate-900">
            EDA Results
          </h3>

        </div>

        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">

          <StatCard
            title="Total Rows"
            value={numberFormat(overview.rows)}
            icon={Database}
          />

          <StatCard
            title="Total Columns"
            value={numberFormat(overview.columns)}
            icon={Layers}
          />

          <StatCard
            title="Numerical Columns"
            value={numberFormat(detected.numerical?.length)}
            icon={Activity}
          />

          <StatCard
            title="Generated Charts"
            value={numberFormat(charts.length)}
            icon={BarChart3}
          />

        </div>

      </section>


      {/* Column detection */}

      <section className="space-y-3">

        <h3 className="font-bold text-slate-900">
          Automatic Column Detection
        </h3>

        <div className="grid gap-4 lg:grid-cols-3">

          <ColumnTypeCard
            title="Numerical Columns"
            columns={detected.numerical || []}
            color="text-indigo-700"
          />

          <ColumnTypeCard
            title="Categorical Columns"
            columns={detected.categorical || []}
            color="text-emerald-700"
          />

          <ColumnTypeCard
            title="Datetime Columns"
            columns={detected.datetime || []}
            color="text-amber-700"
          />

        </div>

      </section>


      {/* Numerical statistics */}

      <NumericalAnalysis analysis={numerical} />


      {/* Categorical statistics */}

      <CategoricalAnalysis analysis={categorical} />


      {/* Correlation analysis */}

      <section className="rounded-2xl border border-slate-200 bg-white p-5">

        <h3 className="font-bold text-slate-900">
          Correlation Analysis
        </h3>

        <p className="mt-1 text-sm text-slate-500">
          Correlation coefficients between detected numerical columns.
        </p>

        {!correlation ? (

          <p className="mt-4 text-sm text-slate-500">
            At least two numerical columns are required for correlation analysis.
          </p>

        ) : (

          <div className="mt-4 overflow-x-auto">

            <table className="min-w-full text-left text-sm">

              <thead className="bg-slate-50">

                <tr>

                  <th className="px-4 py-3">
                    Column
                  </th>

                  {Object.keys(correlation).map(column => (

                    <th key={column} className="px-4 py-3">
                      {column}
                    </th>

                  ))}

                </tr>

              </thead>

              <tbody className="divide-y divide-slate-100">

                {Object.entries(correlation).map(
                  ([rowName, values]) => (

                    <tr key={rowName}>

                      <td className="whitespace-nowrap px-4 py-3 font-semibold">
                        {rowName}
                      </td>

                      {Object.keys(correlation).map(column => (

                        <td key={column} className="px-4 py-3">

                          {values[column] === null ||
                           values[column] === undefined
                            ? "—"
                            : Number(values[column]).toFixed(2)}

                        </td>

                      ))}

                    </tr>

                  )
                )}

              </tbody>

            </table>

          </div>

        )}

      </section>


      {/* Generated charts */}

      <section>

        <div className="mb-4 flex items-center gap-2">

          <Image size={21} className="text-indigo-600" />

          <div>

            <h3 className="font-bold text-slate-900">
              Generated Visualizations
            </h3>

            <p className="mt-1 text-sm text-slate-500">
              Charts generated by the Python EDA engine.
            </p>

          </div>

        </div>


        {charts.length === 0 ? (

          <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
            No charts were generated for this dataset.
          </div>

        ) : (

          <div className="grid gap-5 lg:grid-cols-2">

            {charts.map((chartPath, index) => {

              const filename = String(chartPath)
                .split(/[\\/]/)
                .pop();

              const imageUrl = getEdaChartUrl(
                datasetId,
                chartPath
              );

              return (

                <div
                  key={`${filename}-${index}`}
                  className="overflow-hidden rounded-2xl border border-slate-200 bg-white"
                >

                  <div className="flex items-center justify-between gap-2 border-b border-slate-200 p-4">

                    <h4 className="font-semibold text-slate-800">
                      {formatTitle(filename)}
                    </h4>

                    <div className="flex items-center gap-2">
                      <a
                        href={imageUrl}
                        download={filename}
                        className="rounded-lg border border-slate-200 p-1.5 text-slate-500 hover:bg-slate-50 hover:text-indigo-600"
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
                        className="rounded-lg border border-slate-200 p-1.5 text-slate-500 hover:bg-slate-50 hover:text-indigo-600"
                        title="Expand chart"
                      >
                        <Maximize2 size={15} />
                      </button>
                    </div>

                  </div>

                  <div className="flex min-h-48 items-center justify-center bg-white p-3">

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
      <EDAResults
        datasetId={datasetId}
        report={report}
        onZoomChart={setZoomedChart}
      />
      {zoomedChart && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/75 p-4"
          onClick={() => setZoomedChart(null)}
        >
          <div
            className="max-h-[90vh] w-full max-w-4xl overflow-hidden rounded-2xl bg-white shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3">
              <h4 className="font-bold text-slate-900">{zoomedChart.title}</h4>
              <button
                type="button"
                onClick={() => setZoomedChart(null)}
                className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
              >
                <X size={18} />
              </button>
            </div>
            <div className="p-4 text-center">
              <img
                src={zoomedChart.url}
                alt={zoomedChart.title}
                className="mx-auto max-h-[75vh] w-auto object-contain"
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


  // Clear old results when the dataset changes.
  function handleDatasetChange(value) {

    setManualDatasetId(value);

    setReport(null);

    setError("");

    setMessage("");

  }


  // Run EDA using the selected dataset.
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

      setMessage(
        response.message || "EDA completed successfully."
      );

    } catch (err) {

      console.error("EDA error:", err);

      setError(
        err.response?.data?.detail ||
        "EDA failed. Check the backend terminal."
      );

    } finally {

      setLoading(false);

    }

  }


  return (

    <div className="space-y-6">

      {/* Heading */}

      <section className="flex flex-wrap items-center justify-between gap-4">

        <div>
          <h2 className="text-2xl font-bold text-slate-900">
            Exploratory Data Analysis & Visualizations
          </h2>

          <p className="mt-2 text-sm text-slate-500">
            Explore interactive charts, distributions, column types, statistical patterns, and correlations.
          </p>
        </div>

        {datasetId && (
          <div className="flex flex-wrap gap-2">
            <a
              href={getExportUrl(datasetId, "pdf")}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <FileDown size={15} className="text-indigo-600" />
              Export PDF
            </a>
            <a
              href={getExportUrl(datasetId, "excel")}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <FileDown size={15} className="text-emerald-600" />
              Export Excel
            </a>
            <a
              href={getExportUrl(datasetId, "csv")}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <FileDown size={15} className="text-slate-600" />
              CSV
            </a>
          </div>
        )}

      </section>


      {/* Dataset selection */}

      <section className="rounded-2xl border border-slate-200 bg-white p-5">

        <div className="grid gap-4 md:grid-cols-[1fr_auto] md:items-end">

          <div>

            <label
              htmlFor="eda-dataset"
              className="mb-2 block text-sm font-semibold text-slate-700"
            >
              Select Dataset
            </label>

            <select
              id="eda-dataset"
              value={datasetId}
              onChange={event =>
                handleDatasetChange(event.target.value)
              }
              className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-500"
            >

              <option value="">
                Choose a dataset
              </option>

              {datasets.map(dataset => (

                <option
                  key={dataset.id}
                  value={dataset.id}
                >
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

            {loading ? (

              <LoaderCircle
                size={18}
                className="animate-spin"
              />

            ) : (

              <Play size={18} />

            )}

            {loading ? "Analyzing..." : "Run Full EDA"}

          </button>

        </div>


        <p className="mt-3 flex items-center gap-2 text-xs text-slate-500">

          <CalendarDays size={14} />

          EDA uses the cleaned dataset when available.

        </p>

      </section>

      {/* Interactive Chart Explorer */}

      <InteractiveChart datasetId={datasetId} />


      {/* Error */}

      {error && (

        <div className="rounded-xl border border-red-200 bg-red-50 p-4">

          <div className="flex items-center gap-2 font-semibold text-red-700">

            <AlertTriangle size={18} />

            EDA Failed

          </div>

          <p className="mt-2 text-sm text-red-600">
            {error}
          </p>

        </div>

      )}


      {/* Success */}

      {message && (

        <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4">

          <div className="flex items-center gap-2 font-semibold text-emerald-700">

            <CheckCircle2 size={18} />

            {message}

          </div>

        </div>

      )}


      {/* Loading */}

      {loading && (

        <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center">

          <LoaderCircle
            size={34}
            className="mx-auto animate-spin text-indigo-600"
          />

          <h3 className="mt-4 font-semibold text-slate-800">
            Running Exploratory Data Analysis
          </h3>

          <p className="mt-2 text-sm text-slate-500">
            Detecting columns, calculating statistics and generating charts...
          </p>

        </div>

      )}


      {/* Results */}

      {!loading && report && (

        <EDAResultsWithZoom
          datasetId={datasetId}
          report={report}
        />

      )}


      {/* Initial state */}

      {!loading && !report && !error && (

        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center">

          <BarChart3
            size={42}
            className="mx-auto text-slate-300"
          />

          <h3 className="mt-4 font-semibold text-slate-800">
            No EDA Report Yet
          </h3>

          <p className="mt-2 text-sm text-slate-500">
            Select a dataset and click Run EDA to explore your data.
          </p>

        </div>

      )}

    </div>

  );

}


export default Visualizations;
