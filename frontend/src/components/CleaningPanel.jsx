
import { useState } from "react";

import {
  Sparkles,
  LoaderCircle,
  CheckCircle2,
  AlertTriangle,
  Database,
  Table2,
  FileCheck,
} from "lucide-react";

import { cleanDataset } from "../services/api";


function CleaningPanel({ datasetId }) {

  const [loading, setLoading] = useState(false);

  const [cleaningResult, setCleaningResult] = useState(null);

  const [error, setError] = useState("");

  const [success, setSuccess] = useState("");


  // Function 1: Execute backend cleaning.
  async function handleCleanDataset() {

    if (!datasetId) {
      setError("Please select a dataset first.");
      return;
    }

    try {

      setLoading(true);

      setError("");

      setSuccess("");

      setCleaningResult(null);

      const response = await cleanDataset(datasetId);

      setCleaningResult(response.result);

      setSuccess(
        response.message ||
        "Dataset cleaned and saved successfully."
      );

    } catch (err) {

      console.error("Dataset cleaning error:", err);

      setError(
        err.response?.data?.detail ||
        "Dataset cleaning failed. Check the backend terminal."
      );

    } finally {

      setLoading(false);

    }

  }


  // Function 2: Safely display JSON report values.
  function formatReport(value) {

    if (value === null || value === undefined) {
      return "—";
    }

    if (typeof value === "object") {
      return JSON.stringify(value, null, 2);
    }

    return String(value);

  }


  if (!datasetId) {

    return (

      <section className="rounded-2xl border border-slate-200 bg-white p-6">

        <h3 className="text-lg font-bold text-slate-900">
          Data Cleaning
        </h3>

        <p className="mt-2 text-sm text-slate-500">
          Select a dataset above to start data cleaning.
        </p>

      </section>

    );

  }


  const remainingMissing =
    cleaningResult?.remaining_missing_values || {};


  const missingEntries =
    Object.entries(remainingMissing);


  return (

    <section className="space-y-5">

      {/* Cleaning heading */}

      <div className="rounded-2xl border border-slate-200 bg-white p-6">

        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">

          <div>

            <div className="flex items-center gap-2">

              <Sparkles
                size={22}
                className="text-indigo-600"
              />

              <h3 className="text-xl font-bold text-slate-900">
                Data Cleaning
              </h3>

            </div>

            <p className="mt-2 text-sm text-slate-500">
              Automatically clean the selected dataset using the backend cleaning engine.
            </p>

          </div>


          <button
            type="button"
            onClick={handleCleanDataset}
            disabled={loading}
            className="flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
          >

            {loading ? (

              <LoaderCircle
                size={18}
                className="animate-spin"
              />

            ) : (

              <Sparkles size={18} />

            )}

            {loading ? "Cleaning Dataset..." : "Run Data Cleaning"}

          </button>

        </div>


        <div className="mt-5 rounded-xl bg-indigo-50 p-4">

          <p className="text-sm font-semibold text-indigo-900">
            What happens when you run cleaning?
          </p>

          <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-indigo-800">

            <li>The backend loads the original dataset.</li>

            <li>The cleaning engine processes a copy of the data.</li>

            <li>The cleaned dataset is saved as a CSV file.</li>

            <li>The database records the cleaned file location.</li>

            <li>A cleaning report is saved in analysis history.</li>

          </ul>

        </div>

      </div>


      {/* Error message */}

      {error && (

        <div className="rounded-xl border border-red-200 bg-red-50 p-4">

          <div className="flex items-center gap-2 text-red-700">

            <AlertTriangle size={19} />

            <span className="font-semibold">
              Cleaning Failed
            </span>

          </div>

          <p className="mt-2 text-sm text-red-600">
            {error}
          </p>

        </div>

      )}


      {/* Success message */}

      {success && (

        <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4">

          <div className="flex items-center gap-2 text-emerald-700">

            <CheckCircle2 size={20} />

            <span className="font-semibold">
              Cleaning Completed Successfully
            </span>

          </div>

          <p className="mt-2 text-sm text-emerald-700">
            {success}
          </p>

        </div>

      )}


      {/* Cleaning results */}

      {cleaningResult && (

        <div className="space-y-5">

          <div>

            <h4 className="text-lg font-bold text-slate-900">
              Cleaning Results
            </h4>

            <p className="mt-1 text-sm text-slate-500">
              Results returned by your backend cleaning engine.
            </p>

          </div>


          {/* Summary cards */}

          <div className="grid gap-4 sm:grid-cols-2">

            <div className="rounded-2xl border border-slate-200 bg-white p-5">

              <Database
                size={23}
                className="text-indigo-600"
              />

              <p className="mt-3 text-sm text-slate-500">
                Cleaned Rows
              </p>

              <h3 className="mt-1 text-3xl font-bold text-slate-900">
                {Number(
                  cleaningResult.cleaned_rows || 0
                ).toLocaleString()}
              </h3>

            </div>


            <div className="rounded-2xl border border-slate-200 bg-white p-5">

              <Table2
                size={23}
                className="text-emerald-600"
              />

              <p className="mt-3 text-sm text-slate-500">
                Cleaned Columns
              </p>

              <h3 className="mt-1 text-3xl font-bold text-slate-900">
                {Number(
                  cleaningResult.cleaned_columns || 0
                ).toLocaleString()}
              </h3>

            </div>

          </div>


          {/* Remaining missing values */}

          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white">

            <div className="border-b border-slate-200 p-5">

              <h4 className="font-bold text-slate-900">
                Remaining Missing Values
              </h4>

              <p className="mt-1 text-sm text-slate-500">
                Missing-value count returned for each column after cleaning.
              </p>

            </div>


            {missingEntries.length === 0 ? (

              <p className="p-5 text-sm text-slate-500">
                No missing-value information was returned.
              </p>

            ) : (

              <div className="overflow-x-auto">

                <table className="min-w-full text-left text-sm">

                  <thead className="bg-slate-50 text-xs uppercase text-slate-500">

                    <tr>

                      <th className="px-5 py-3">
                        Column
                      </th>

                      <th className="px-5 py-3">
                        Missing Values
                      </th>

                    </tr>

                  </thead>


                  <tbody className="divide-y divide-slate-100">

                    {missingEntries.map(([column, count]) => (

                      <tr key={column}>

                        <td className="px-5 py-3 font-medium text-slate-700">
                          {column}
                        </td>

                        <td className="px-5 py-3 text-slate-600">
                          {Number(count).toLocaleString()}
                        </td>

                      </tr>

                    ))}

                  </tbody>

                </table>

              </div>

            )}

          </div>


          {/* Cleaning report */}

          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white">

            <div className="flex items-center gap-2 border-b border-slate-200 p-5">

              <FileCheck
                size={21}
                className="text-indigo-600"
              />

              <div>

                <h4 className="font-bold text-slate-900">
                  Detailed Cleaning Report
                </h4>

                <p className="mt-1 text-sm text-slate-500">
                  Full report generated by clean_dataset().
                </p>

              </div>

            </div>


            <div className="overflow-x-auto p-5">

              <pre className="max-h-[500px] overflow-auto whitespace-pre-wrap break-words rounded-xl bg-slate-50 p-4 text-xs leading-6 text-slate-700">
                {formatReport(cleaningResult.cleaning_report)}
              </pre>

            </div>

          </div>

        </div>

      )}

    </section>

  );

}


export default CleaningPanel;
