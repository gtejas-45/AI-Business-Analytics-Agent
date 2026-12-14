
import { useState } from "react";

import {
  Activity,
  BarChart3,
  Database,
  LoaderCircle,
  Play,
  AlertCircle,
  CheckCircle2,
  TrendingUp,
  Calculator,
} from "lucide-react";

import { getKpis } from "../services/api";


const BUSINESS_ROLES = [
  { key: "sales", label: "Sales / Revenue" },
  { key: "profit", label: "Profit" },
  { key: "cost", label: "Cost / Expenses" },
  { key: "salary", label: "Salary" },
  { key: "balance", label: "Account Balance" },
  { key: "transaction_amount", label: "Transaction Amount" },
  { key: "order_id", label: "Order ID" },
  { key: "employee_id", label: "Employee ID" },
  { key: "date", label: "Date" },
  { key: "status", label: "Status" },
];


function formatNumber(value) {

  if (value === null || value === undefined) {
    return "Not available";
  }

  if (typeof value !== "number") {
    return String(value);
  }

  return value.toLocaleString("en-IN", {
    maximumFractionDigits: 2,
  });

}


function formatLabel(value) {

  return String(value)
    .replace(/_/g, " ")
    .replace(/\b\w/g, letter => letter.toUpperCase());

}


function MetricCard({ title, value, icon: Icon }) {

  return (

    <div className="rounded-2xl border border-slate-200 bg-white p-5">

      <div className="flex items-center justify-between">

        <p className="text-sm text-slate-500">
          {title}
        </p>

        <Icon size={21} className="text-indigo-600" />

      </div>

      <h3 className="mt-4 break-words text-2xl font-bold text-slate-900">
        {formatNumber(value)}
      </h3>

    </div>

  );

}


function KPIOverview({ overview }) {

  return (

    <div className="grid gap-4 sm:grid-cols-2">

      <MetricCard
        title="Total Records"
        value={overview?.rows}
        icon={Database}
      />

      <MetricCard
        title="Total Columns"
        value={overview?.columns}
        icon={Activity}
      />

    </div>

  );

}


function SemanticMapping({
  suggestions,
  mapping,
  onMappingChange,
}) {

  const roles = Object.keys(suggestions || {});

  return (

    <section className="rounded-2xl border border-slate-200 bg-white p-5">

      <div className="flex items-center gap-2">

        <Calculator size={21} className="text-indigo-600" />

        <div>

          <h3 className="font-bold text-slate-900">
            Confirm Business Column Mapping
          </h3>

          <p className="mt-1 text-sm text-slate-500">
            Review the suggested columns and confirm their actual meaning.
          </p>

        </div>

      </div>


      {roles.length === 0 ? (

        <p className="mt-5 text-sm text-slate-500">
          No recognized business column names were found.
          General numerical KPIs are still available.
        </p>

      ) : (

        <div className="mt-5 grid gap-4 md:grid-cols-2">

          {roles.map(role => (

            <div key={role}>

              <label
                htmlFor={`mapping-${role}`}
                className="mb-2 block text-sm font-semibold text-slate-700"
              >
                {formatLabel(role)}
              </label>

              <select
                id={`mapping-${role}`}
                value={mapping[role] || ""}
                onChange={event =>
                  onMappingChange(role, event.target.value)
                }
                className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-500"
              >

                <option value="">
                  Do not use this mapping
                </option>

                {suggestions[role].map(column => (

                  <option key={column} value={column}>
                    {column}
                  </option>

                ))}

              </select>

              <p className="mt-1 text-xs text-slate-400">
                Suggested columns: {suggestions[role].join(", ")}
              </p>

            </div>

          ))}

        </div>

      )}

    </section>

  );

}


function GeneralKPISection({ generalKpis }) {

  const metrics = generalKpis?.numerical_metrics || {};

  const uniqueCounts = generalKpis?.unique_counts || {};

  const columns = Object.entries(metrics);

  return (

    <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white">

      <div className="border-b border-slate-200 p-5">

        <h3 className="font-bold text-slate-900">
          General Numerical KPIs
        </h3>

        <p className="mt-1 text-sm text-slate-500">
          Automatically calculated statistics for numerical columns.
        </p>

      </div>


      {columns.length === 0 ? (

        <p className="p-5 text-sm text-slate-500">
          No numerical columns were detected.
        </p>

      ) : (

        <div className="overflow-x-auto">

          <table className="min-w-full text-left text-sm">

            <thead className="bg-slate-50 text-xs uppercase text-slate-500">

              <tr>
                <th className="px-4 py-3">Column</th>
                <th className="px-4 py-3">Count</th>
                <th className="px-4 py-3">Sum</th>
                <th className="px-4 py-3">Mean</th>
                <th className="px-4 py-3">Median</th>
                <th className="px-4 py-3">Minimum</th>
                <th className="px-4 py-3">Maximum</th>
                <th className="px-4 py-3">Std Dev</th>
              </tr>

            </thead>


            <tbody className="divide-y divide-slate-100">

              {columns.map(([column, values]) => (

                <tr key={column} className="hover:bg-slate-50">

                  <td className="whitespace-nowrap px-4 py-3 font-semibold text-slate-800">
                    {column}
                  </td>

                  <td className="px-4 py-3">
                    {formatNumber(values.count)}
                  </td>

                  <td className="px-4 py-3">
                    {formatNumber(values.sum)}
                  </td>

                  <td className="px-4 py-3">
                    {formatNumber(values.mean)}
                  </td>

                  <td className="px-4 py-3">
                    {formatNumber(values.median)}
                  </td>

                  <td className="px-4 py-3">
                    {formatNumber(values.minimum)}
                  </td>

                  <td className="px-4 py-3">
                    {formatNumber(values.maximum)}
                  </td>

                  <td className="px-4 py-3">
                    {formatNumber(values.standard_deviation)}
                  </td>

                </tr>

              ))}

            </tbody>

          </table>

        </div>

      )}


      <div className="border-t border-slate-200 p-5">

        <h4 className="mb-3 text-sm font-semibold text-slate-700">
          Unique Values Per Column
        </h4>

        <div className="flex flex-wrap gap-2">

          {Object.entries(uniqueCounts).map(([column, count]) => (

            <span
              key={column}
              className="rounded-lg bg-slate-100 px-3 py-2 text-xs text-slate-700"
            >
              {column}: {formatNumber(count)}
            </span>

          ))}

        </div>

      </div>

    </section>

  );

}


function BusinessKPISection({ businessKpis }) {

  const metrics = Object.entries(businessKpis || {});

  return (

    <section className="rounded-2xl border border-slate-200 bg-white p-5">

      <div className="mb-5 flex items-center gap-2">

        <TrendingUp size={22} className="text-emerald-600" />

        <div>

          <h3 className="font-bold text-slate-900">
            Business-Specific KPIs
          </h3>

          <p className="mt-1 text-sm text-slate-500">
            Metrics calculated from your confirmed column mappings.
          </p>

        </div>

      </div>


      {metrics.length === 0 ? (

        <p className="text-sm text-slate-500">
          No business-specific KPIs were calculated.
          Confirm the mappings above and click Calculate KPIs.
        </p>

      ) : (

        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">

          {metrics.map(([key, value]) => (

            <MetricCard
              key={key}
              title={formatLabel(key)}
              value={value}
              icon={BarChart3}
            />

          ))}

        </div>

      )}

    </section>

  );

}


function KPIDashboard({ datasets = [] }) {

  const [datasetId, setDatasetId] = useState("");

  const [report, setReport] = useState(null);

  const [mapping, setMapping] = useState({});

  const [loading, setLoading] = useState(false);

  const [error, setError] = useState("");

  const [message, setMessage] = useState("");


  function handleDatasetChange(value) {

    setDatasetId(value);

    setReport(null);

    setMapping({});

    setError("");

    setMessage("");

  }


  function handleMappingChange(role, column) {

    setMapping(previous => ({

      ...previous,

      [role]: column,

    }));

  }


  async function handleCalculateKPIs() {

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
        mapping
      );

      setReport(response.kpi_report);

      setMessage(
        response.message || "KPI calculation completed successfully."
      );

    } catch (err) {

      console.error("KPI calculation error:", err);

      setError(
        err.response?.data?.detail ||
        "KPI calculation failed. Check the backend terminal."
      );

    } finally {

      setLoading(false);

    }

  }


  return (

    <div className="space-y-6">

      {/* Page heading */}

      <section>

        <h2 className="text-2xl font-bold text-slate-900">
          KPI Dashboard
        </h2>

        <p className="mt-2 text-sm text-slate-500">
          Automatically calculate general and business-specific metrics from uploaded datasets.
        </p>

      </section>


      {/* Dataset selection */}

      <section className="rounded-2xl border border-slate-200 bg-white p-5">

        <label
          htmlFor="kpi-dataset"
          className="mb-2 block text-sm font-semibold text-slate-700"
        >
          Select Dataset
        </label>

        <div className="grid gap-4 md:grid-cols-[1fr_auto]">

          <select
            id="kpi-dataset"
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
                {dataset.name}
              </option>

            ))}

          </select>


          <button
            type="button"
            onClick={handleCalculateKPIs}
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

            {loading ? "Calculating..." : "Calculate KPIs"}

          </button>

        </div>

        <p className="mt-3 text-xs text-slate-500">
          The KPI engine uses the cleaned dataset when one is available.
        </p>

      </section>


      {/* Error */}

      {error && (

        <div className="rounded-xl border border-red-200 bg-red-50 p-4">

          <div className="flex items-center gap-2 font-semibold text-red-700">

            <AlertCircle size={18} />

            KPI Calculation Failed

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
            size={35}
            className="mx-auto animate-spin text-indigo-600"
          />

          <h3 className="mt-4 font-semibold text-slate-800">
            Calculating Dataset KPIs
          </h3>

          <p className="mt-2 text-sm text-slate-500">
            Analyzing numerical columns and business metrics...
          </p>

        </div>

      )}


      {/* KPI report */}

      {!loading && report && (

        <div className="space-y-6">

          <KPIOverview
            overview={report.dataset_overview}
          />


          <SemanticMapping
            suggestions={report.semantic_suggestions}
            mapping={mapping}
            onMappingChange={handleMappingChange}
          />


          <div className="flex flex-wrap items-center justify-between gap-3">

            <p className="text-sm text-slate-500">
              After confirming the mappings, calculate again to refresh business KPIs.
            </p>

            <button
              type="button"
              onClick={handleCalculateKPIs}
              disabled={loading}
              className="rounded-xl bg-emerald-600 px-5 py-3 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
            >
              Confirm Mapping & Recalculate
            </button>

          </div>


          <BusinessKPISection
            businessKpis={report.business_kpis}
          />


          <GeneralKPISection
            generalKpis={report.general_kpis}
          />

        </div>

      )}


      {/* Empty state */}

      {!loading && !report && !error && (

        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center">

          <BarChart3
            size={42}
            className="mx-auto text-slate-300"
          />

          <h3 className="mt-4 font-semibold text-slate-800">
            No KPI Report Yet
          </h3>

          <p className="mt-2 text-sm text-slate-500">
            Select a dataset and click Calculate KPIs to begin.
          </p>

        </div>

      )}

    </div>

  );

}


export default KPIDashboard;
