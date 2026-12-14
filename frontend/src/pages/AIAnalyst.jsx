
import { useEffect, useState } from "react";

import {
  Bot,
  Sparkles,
  Send,
  Database,
  BrainCircuit,
  CheckCircle2,
  AlertCircle,
  Loader2,
  Lightbulb,
  ChevronDown,
  ChevronUp,
  Cpu,
  ShieldAlert,
} from "lucide-react";

import { runAIAnalysis } from "../services/api";


const suggestedQuestions = [
  "Analyze the dataset and summarize its important business insights.",

  "Which category has the highest total sales and lowest total profit?",

  "Find unusual patterns and potential business risks.",

  "Compare the performance of different business categories.",

  "What actions can improve business performance?",
];


function AIAnalyst({ datasets = [] }) {

  // --------------------------------------------------
  // STATE
  // --------------------------------------------------

  const [selectedDatasetId, setSelectedDatasetId] =
    useState("");

  const [question, setQuestion] =
    useState("");

  const [metricColumn, setMetricColumn] =
    useState("");

  const [enableLLM, setEnableLLM] =
    useState(false);

  const [loading, setLoading] =
    useState(false);

  const [response, setResponse] =
    useState(null);

  const [error, setError] =
    useState("");

  const [showAgentResults, setShowAgentResults] =
    useState(false);


  // --------------------------------------------------
  // SELECT FIRST DATASET WHEN DATASETS LOAD
  // --------------------------------------------------

  useEffect(() => {

    if (datasets.length > 0 && !selectedDatasetId) {

      const firstDataset =
        datasets[0].dataset_id || datasets[0].id;

      setSelectedDatasetId(firstDataset);

    }

  }, [datasets, selectedDatasetId]);


  // --------------------------------------------------
  // SELECTED DATASET DETAILS
  // --------------------------------------------------

  const selectedDataset = datasets.find(
    (dataset) =>
      (dataset.dataset_id || dataset.id) === selectedDatasetId
  );


  // --------------------------------------------------
  // RUN ANALYSIS
  // --------------------------------------------------

  async function handleRunAnalysis() {

    if (!selectedDatasetId) {

      setError("Please select a dataset.");

      return;
    }

    if (!question.trim()) {

      setError("Please enter a business question.");

      return;
    }

    try {

      setLoading(true);

      setError("");

      setResponse(null);

      setShowAgentResults(false);


      const result = await runAIAnalysis(

        selectedDatasetId,

        {
          question: question.trim(),

          enable_llm_agents: enableLLM,

          metric_column: metricColumn.trim() || null,

          semantic_mapping: {},
        }

      );


      setResponse(result);

    } catch (err) {

      console.error(
        "AI analysis error:",
        err
      );

      const detail = err.response?.data?.detail;

      if (typeof detail === "string") {

        setError(detail);

      } else if (detail) {

        setError(JSON.stringify(detail, null, 2));

      } else if (err.code === "ECONNABORTED") {

        setError(
          "Analysis timed out. Try a smaller dataset or disable LLM calls."
        );

      } else {

        setError(
          "Unable to complete AI analysis. Check the backend terminal."
        );

      }

    } finally {

      setLoading(false);

    }

  }


  // --------------------------------------------------
  // FORMAT AGENT NAMES
  // --------------------------------------------------

  function formatAgentName(name) {

    return String(name || "")
      .replaceAll("_", " ")
      .replace(/\b\w/g, (letter) => letter.toUpperCase());

  }


  // --------------------------------------------------
  // RENDER
  // --------------------------------------------------

  return (

    <div className="space-y-6">

      {/* PAGE HEADER */}

      <div className="flex flex-wrap items-center justify-between gap-4">

        <div>

          <div className="flex items-center gap-2">

            <div className="rounded-xl bg-indigo-100 p-2 text-indigo-700">

              <Bot size={25} />

            </div>

            <h2 className="text-2xl font-bold text-slate-900">

              AI Business Analyst

            </h2>

          </div>

          <p className="mt-2 text-sm text-slate-500">

            Ask questions, discover business insights and receive
            recommendations using your multi-agent AI system.

          </p>

        </div>

        <div className="rounded-xl border border-indigo-100 bg-indigo-50 px-4 py-2">

          <div className="flex items-center gap-2 text-sm font-semibold text-indigo-700">

            <Sparkles size={17} />

            InsightForge AI

          </div>

          <p className="mt-1 text-xs text-indigo-500">

            Multi-Agent Intelligence

          </p>

        </div>

      </div>


      {/* DATASET AND QUESTION PANEL */}

      <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">

        <div className="mb-6 flex items-center gap-2">

          <Database size={20} className="text-indigo-600" />

          <h3 className="text-lg font-bold text-slate-900">

            Analysis Configuration

          </h3>

        </div>


        {/* DATASET SELECTION */}

        <div>

          <label className="mb-2 block text-sm font-semibold text-slate-700">

            Select Dataset

          </label>

          <select

            value={selectedDatasetId}

            onChange={(event) => {

              setSelectedDatasetId(event.target.value);

              setResponse(null);

              setError("");

            }}

            disabled={loading}

            className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"

          >

            <option value="">

              Select an uploaded dataset

            </option>

            {datasets.map((dataset) => {

              const id =
                dataset.dataset_id || dataset.id;

              const name =
                dataset.filename || dataset.name;

              return (

                <option key={id} value={id}>

                  {name}

                </option>

              );

            })}

          </select>

          {selectedDataset && (

            <div className="mt-3 flex flex-wrap gap-4 text-xs text-slate-500">

              <span>

                Rows: {selectedDataset.rows ?? "—"}

              </span>

              <span>

                Columns: {selectedDataset.columns ?? "—"}

              </span>

              <span>

                File: {selectedDataset.filename || selectedDataset.name}

              </span>

            </div>

          )}

          {datasets.length === 0 && (

            <p className="mt-2 text-sm text-amber-600">

              No datasets available. Upload a dataset from the Datasets page first.

            </p>

          )}

        </div>


        {/* QUESTION INPUT */}

        <div className="mt-6">

          <label className="mb-2 block text-sm font-semibold text-slate-700">

            Ask Your Business Question

          </label>

          <textarea

            value={question}

            onChange={(event) => setQuestion(event.target.value)}

            placeholder="Example: Analyze total sales and profit by category. Identify the highest-performing category and recommend business actions."

            rows={5}

            maxLength={2000}

            disabled={loading}

            className="w-full resize-y rounded-xl border border-slate-300 px-4 py-3 text-sm leading-6 outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"

          />

          <div className="mt-1 text-right text-xs text-slate-400">

            {question.length}/2000 characters

          </div>

        </div>


        {/* OPTIONAL METRIC COLUMN */}

        <div className="mt-5">

          <label className="mb-2 block text-sm font-semibold text-slate-700">

            Metric Column

            <span className="ml-2 font-normal text-slate-400">

              Optional – useful for root-cause analysis

            </span>

          </label>

          <input

            type="text"

            value={metricColumn}

            onChange={(event) => setMetricColumn(event.target.value)}

            placeholder="Example: Profit or Salary"

            disabled={loading}

            className="w-full rounded-xl border border-slate-300 px-4 py-3 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"

          />

          <p className="mt-1 text-xs text-slate-400">

            Enter the exact numeric column name from your dataset when asking why a metric changes.

          </p>

        </div>


        {/* LLM CONFIGURATION */}

        <div className="mt-6 rounded-xl border border-slate-200 bg-slate-50 p-4">

          <div className="flex flex-wrap items-center justify-between gap-4">

            <div className="flex items-center gap-3">

              <div className="rounded-lg bg-violet-100 p-2 text-violet-700">

                <BrainCircuit size={20} />

              </div>

              <div>

                <p className="text-sm font-semibold text-slate-800">

                  Enable LLM-powered agents

                </p>

                <p className="mt-1 text-xs text-slate-500">

                  Uses your configured LLM provider when selected agents need it.

                </p>

              </div>

            </div>

            <label className="flex cursor-pointer items-center gap-2">

              <input

                type="checkbox"

                checked={enableLLM}

                onChange={(event) => setEnableLLM(event.target.checked)}

                disabled={loading}

                className="h-4 w-4 accent-indigo-600"

              />

              <span className="text-sm font-semibold text-slate-700">

                {enableLLM ? "Enabled" : "Disabled"}

              </span>

            </label>

          </div>

          {enableLLM && (

            <p className="mt-3 text-xs leading-5 text-amber-700">

              LLM requests consume provider quota. If the provider is rate-limited
              or unavailable, the affected agent may return an error while other
              agents continue where possible.

            </p>

          )}

        </div>


        {/* RUN BUTTON */}

        <div className="mt-6 flex flex-wrap items-center gap-3">

          <button

            type="button"

            onClick={handleRunAnalysis}

            disabled={
              loading ||
              !selectedDatasetId ||
              !question.trim()
            }

            className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-6 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"

          >

            {loading ? (

              <>

                <Loader2 size={18} className="animate-spin" />

                Analyzing Dataset...

              </>

            ) : (

              <>

                <Send size={17} />

                Run AI Analysis

              </>

            )}

          </button>


          <button

            type="button"

            onClick={() => {

              setQuestion("");

              setMetricColumn("");

              setResponse(null);

              setError("");

            }}

            disabled={loading}

            className="rounded-xl border border-slate-300 px-5 py-3 text-sm font-semibold text-slate-600 hover:bg-slate-50 disabled:opacity-50"

          >

            Clear

          </button>

        </div>

      </div>


      {/* SUGGESTED QUESTIONS */}

      <div className="rounded-2xl border border-slate-200 bg-white p-6">

        <div className="mb-4 flex items-center gap-2">

          <Lightbulb size={19} className="text-amber-500" />

          <h3 className="font-bold text-slate-900">

            Suggested Business Questions

          </h3>

        </div>

        <div className="grid gap-3 md:grid-cols-2">

          {suggestedQuestions.map((item, index) => (

            <button

              key={index}

              type="button"

              disabled={loading}

              onClick={() => {

                setQuestion(item);

                setError("");

              }}

              className="rounded-xl border border-slate-200 p-4 text-left text-sm text-slate-600 transition hover:border-indigo-300 hover:bg-indigo-50 hover:text-indigo-700 disabled:opacity-50"

            >

              {item}

            </button>

          ))}

        </div>

      </div>


      {/* ERROR MESSAGE */}

      {error && (

        <div className="rounded-xl border border-red-200 bg-red-50 p-4">

          <div className="flex items-start gap-3">

            <AlertCircle size={20} className="mt-0.5 shrink-0 text-red-600" />

            <div>

              <p className="font-semibold text-red-800">

                Analysis could not be completed

              </p>

              <pre className="mt-2 whitespace-pre-wrap break-words text-sm text-red-700">

                {error}

              </pre>

            </div>

          </div>

        </div>

      )}


      {/* LOADING MESSAGE */}

      {loading && (

        <div className="rounded-2xl border border-indigo-200 bg-indigo-50 p-6">

          <div className="flex items-center gap-3">

            <Loader2 size={25} className="animate-spin text-indigo-600" />

            <div>

              <p className="font-semibold text-indigo-900">

                Your AI agents are analyzing the dataset

              </p>

              <p className="mt-1 text-sm text-indigo-600">

                This may take some time depending on dataset size and LLM usage.

              </p>

            </div>

          </div>

        </div>

      )}


      {/* ANALYSIS RESPONSE */}

      {response && (

        <div className="space-y-5">


          {/* RESPONSE HEADER */}

          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">

            <div className="flex flex-wrap items-center justify-between gap-3">

              <div className="flex items-center gap-2">

                <Sparkles size={21} className="text-indigo-600" />

                <h3 className="text-lg font-bold text-slate-900">

                  AI Analysis Report

                </h3>

              </div>

              <span className={

                response.status === "success"

                  ? "rounded-full bg-green-100 px-3 py-1 text-xs font-semibold text-green-700"

                  : response.status === "partial"

                    ? "rounded-full bg-amber-100 px-3 py-1 text-xs font-semibold text-amber-700"

                    : "rounded-full bg-red-100 px-3 py-1 text-xs font-semibold text-red-700"

              }>

                {String(response.status || "unknown").toUpperCase()}

              </span>

            </div>

            <p className="mt-3 text-sm text-slate-500">

              Dataset: {response.dataset_name}

            </p>

            <p className="mt-1 text-sm text-slate-500">

              Question: {response.question}

            </p>

          </div>


          {/* DATASET OVERVIEW */}

          {response.dataset_overview && (

            <div className="grid gap-4 sm:grid-cols-3">

              <div className="rounded-xl border border-slate-200 bg-white p-5">

                <p className="text-xs font-semibold uppercase text-slate-400">

                  Rows

                </p>

                <p className="mt-2 text-2xl font-bold text-slate-900">

                  {response.dataset_overview.rows}

                </p>

              </div>

              <div className="rounded-xl border border-slate-200 bg-white p-5">

                <p className="text-xs font-semibold uppercase text-slate-400">

                  Columns

                </p>

                <p className="mt-2 text-2xl font-bold text-slate-900">

                  {response.dataset_overview.columns}

                </p>

              </div>

              <div className="rounded-xl border border-slate-200 bg-white p-5">

                <p className="text-xs font-semibold uppercase text-slate-400">

                  Agents Executed

                </p>

                <p className="mt-2 text-2xl font-bold text-slate-900">

                  {response.executed_agents?.length || 0}

                </p>

              </div>

            </div>

          )}


          {/* FINAL ANSWER */}

          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">

            <div className="mb-4 flex items-center gap-2">

              <Bot size={21} className="text-indigo-600" />

              <h3 className="text-lg font-bold text-slate-900">

                Final Business Analysis

              </h3>

            </div>

            <div className="whitespace-pre-wrap break-words text-sm leading-7 text-slate-700">

              {response.answer || "No final answer was generated."}

            </div>

          </div>


          {/* AGENT EXECUTION */}

          <div className="rounded-2xl border border-slate-200 bg-white p-6">

            <div className="mb-4 flex items-center gap-2">

              <Cpu size={20} className="text-indigo-600" />

              <h3 className="text-lg font-bold text-slate-900">

                Agent Execution Summary

              </h3>

            </div>


            <div className="grid gap-4 md:grid-cols-2">

              <div className="rounded-xl bg-slate-50 p-4">

                <p className="mb-3 text-sm font-semibold text-slate-700">

                  Selected Agents

                </p>

                {response.selected_agents?.length > 0 ? (

                  response.selected_agents.map((agent) => (

                    <div key={agent} className="mb-2 flex items-center gap-2 text-sm text-slate-600">

                      <BrainCircuit size={15} className="text-indigo-500" />

                      {formatAgentName(agent)}

                    </div>

                  ))

                ) : (

                  <p className="text-sm text-slate-400">

                    No agents selected.

                  </p>

                )}

              </div>


              <div className="rounded-xl bg-slate-50 p-4">

                <p className="mb-3 text-sm font-semibold text-slate-700">

                  Executed Agents

                </p>

                {response.executed_agents?.length > 0 ? (

                  response.executed_agents.map((agent) => (

                    <div key={agent} className="mb-2 flex items-center gap-2 text-sm text-slate-600">

                      <CheckCircle2 size={15} className="text-green-600" />

                      {formatAgentName(agent)}

                    </div>

                  ))

                ) : (

                  <p className="text-sm text-slate-400">

                    No agents completed successfully.

                  </p>

                )}

              </div>

            </div>

          </div>


          {/* AGENT RESULTS */}

          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white">

            <button

              type="button"

              onClick={() => setShowAgentResults(!showAgentResults)}

              className="flex w-full items-center justify-between p-5 text-left"

            >

              <div>

                <h3 className="font-bold text-slate-900">

                  Detailed Agent Results

                </h3>

                <p className="mt-1 text-xs text-slate-500">

                  View the structured outputs returned by individual agents.

                </p>

              </div>

              {showAgentResults ? (

                <ChevronUp size={20} />

              ) : (

                <ChevronDown size={20} />

              )}

            </button>


            {showAgentResults && (

              <div className="space-y-4 border-t border-slate-200 p-5">

                {Object.entries(response.agent_results || {}).map(

                  ([agent, result]) => (

                    <div key={agent} className="rounded-xl bg-slate-50 p-4">

                      <h4 className="mb-2 text-sm font-bold text-slate-800">

                        {formatAgentName(agent)}

                      </h4>

                      {result ? (

                        <pre className="max-h-96 overflow-auto whitespace-pre-wrap break-words text-xs leading-5 text-slate-600">

                          {JSON.stringify(result, null, 2)}

                        </pre>

                      ) : (

                        <p className="text-xs text-slate-400">

                          This agent did not return a result for this question.

                        </p>

                      )}

                    </div>

                  )

                )}

              </div>

            )}

          </div>


          {/* ERRORS */}

          {response.errors?.length > 0 && (

            <div className="rounded-xl border border-amber-200 bg-amber-50 p-5">

              <div className="mb-3 flex items-center gap-2">

                <ShieldAlert size={19} className="text-amber-700" />

                <h3 className="font-bold text-amber-900">

                  Agent Warnings and Errors

                </h3>

              </div>

              {response.errors.map((item, index) => (

                <div key={index} className="mb-2 text-sm text-amber-800">

                  <strong>{formatAgentName(item.agent || item.module)}:</strong>{" "}

                  {item.error || item.message}

                </div>

              ))}

            </div>

          )}


        </div>

      )}

    </div>

  );

}


export default AIAnalyst;
