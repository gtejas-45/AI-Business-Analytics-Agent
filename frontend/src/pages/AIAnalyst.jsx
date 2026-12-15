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
  Clock,
  FileDown,
  MessageSquarePlus,
  TrendingUp,
  SkipForward,
  Image as ImageIcon,
} from "lucide-react";

import {
  getDatasetColumns,
  getEdaChartUrl,
  getExportUrl,
  runAIAnalysis,
} from "../services/api";

const suggestedQuestions = [
  "Analyze the dataset and summarize its important business insights.",
  "Why did profit change across categories and regions? Recommend actions.",
  "Find unusual patterns and potential business risks.",
  "Generate charts and compare the performance of different categories.",
  "What actions can improve business performance?",
];

function formatAgentName(name) {
  return String(name || "")
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function PriorityBadge({ priority }) {
  const p = String(priority || "Medium").toLowerCase();
  const cls =
    p === "high"
      ? "bg-red-100 text-red-700"
      : p === "low"
        ? "bg-slate-100 text-slate-700"
        : "bg-amber-100 text-amber-700";

  return (
    <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${cls}`}>
      {priority || "Medium"} Priority
    </span>
  );
}

function AIAnalyst({ datasets = [], selectedDatasetId: globalDatasetId = "" }) {
  const [manualDatasetId, setManualDatasetId] = useState("");
  const selectedDatasetId =
    manualDatasetId ||
    globalDatasetId ||
    (datasets[0]?.dataset_id || datasets[0]?.id || "");

  const [columnsState, setColumnsState] = useState({ id: "", data: null });
  const [question, setQuestion] = useState("");
  const [metricColumn, setMetricColumn] = useState("");
  const [enableLLM, setEnableLLM] = useState(false);

  const [loading, setLoading] = useState(false);
  const [response, setResponse] = useState(null);
  const [conversationTurns, setConversationTurns] = useState([]);
  const [error, setError] = useState("");
  const [showAgentResults, setShowAgentResults] = useState(false);

  useEffect(() => {
    let active = true;
    if (!selectedDatasetId) return;
    getDatasetColumns(selectedDatasetId)
      .then((data) => {
        if (active) setColumnsState({ id: selectedDatasetId, data });
      })
      .catch(() => {
        if (active) setColumnsState({ id: selectedDatasetId, data: null });
      });
    return () => {
      active = false;
    };
  }, [selectedDatasetId]);

  const columnsInfo =
    columnsState.id === selectedDatasetId ? columnsState.data : null;

  const selectedDataset = datasets.find(
    (dataset) => (dataset.dataset_id || dataset.id) === selectedDatasetId
  );

  const numericColumns = columnsInfo?.detected_columns?.numerical || [];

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
      setShowAgentResults(false);

      const cleanQuestion = question.trim();
      const result = await runAIAnalysis(selectedDatasetId, {
        question: cleanQuestion,
        enable_llm_agents: enableLLM,
        metric_column: metricColumn.trim() || null,
        semantic_mapping: {},
        conversation_history: conversationTurns.map((turn) => ({
          question: turn.question,
          answer: turn.answer,
        })),
      });

      setResponse(result);
      setConversationTurns((prev) => [
        ...prev,
        {
          question: cleanQuestion,
          answer: result.answer,
          status: result.status,
          executed_agents: result.executed_agents || [],
          timestamp: new Date().toLocaleTimeString(),
        },
      ]);
      setQuestion("");
    } catch (err) {
      console.error("AI analysis error:", err);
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
          "Unable to complete AI analysis. Check that the backend server is running."
        );
      }
    } finally {
      setLoading(false);
    }
  }

  function handleNewConversation() {
    setConversationTurns([]);
    setResponse(null);
    setQuestion("");
    setError("");
  }

  const decisionSupport = response?.agent_results?.decision_support;
  const rootCause = response?.agent_results?.root_cause;
  const mlResult = response?.agent_results?.ml_prediction;
  const visualizationResult = response?.agent_results?.visualization;

  const recommendations = decisionSupport?.recommendations || [];
  const risks = decisionSupport?.risks || [];
  const generatedCharts = visualizationResult?.charts || [];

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
            Ask business questions, ask follow-ups with context, and receive structured
            recommendations from your multi-agent AI system.
          </p>
        </div>

        <div className="flex items-center gap-3">
          {conversationTurns.length > 0 && (
            <button
              type="button"
              onClick={handleNewConversation}
              disabled={loading}
              className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50"
            >
              <MessageSquarePlus size={16} />
              New Conversation ({conversationTurns.length})
            </button>
          )}

          <div className="rounded-xl border border-indigo-100 bg-indigo-50 px-4 py-2">
            <div className="flex items-center gap-2 text-sm font-semibold text-indigo-700">
              <Sparkles size={17} />
              InsightForge AI
            </div>
            <p className="mt-0.5 text-xs text-indigo-500">
              Multi-Agent Intelligence
            </p>
          </div>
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

        <div className="grid gap-5 md:grid-cols-2">
          {/* DATASET SELECTION */}
          <div>
            <label className="mb-2 block text-sm font-semibold text-slate-700">
              Select Dataset
            </label>
            <select
              value={selectedDatasetId}
              onChange={(event) => {
                setManualDatasetId(event.target.value);
                setMetricColumn("");
                setResponse(null);
                setConversationTurns([]);
                setError("");
              }}
              disabled={loading}
              className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
            >
              <option value="">Select an uploaded dataset</option>
              {datasets.map((dataset) => {
                const id = dataset.dataset_id || dataset.id;
                const name = dataset.filename || dataset.name;
                return (
                  <option key={id} value={id}>
                    {name} ({dataset.rows ?? "?"} rows)
                  </option>
                );
              })}
            </select>

            {selectedDataset && (
              <div className="mt-2 flex flex-wrap gap-4 text-xs text-slate-500">
                <span>Rows: {selectedDataset.rows ?? "—"}</span>
                <span>Columns: {selectedDataset.columns ?? "—"}</span>
              </div>
            )}

            {datasets.length === 0 && (
              <p className="mt-2 text-sm text-amber-600">
                No datasets available. Upload a dataset from the Datasets page first.
              </p>
            )}
          </div>

          {/* METRIC COLUMN DROPDOWN */}
          <div>
            <label className="mb-2 block text-sm font-semibold text-slate-700">
              Focus Metric Column
              <span className="ml-2 font-normal text-slate-400">
                Optional (auto-detected if omitted)
              </span>
            </label>
            {numericColumns.length > 0 ? (
              <select
                value={metricColumn}
                onChange={(event) => setMetricColumn(event.target.value)}
                disabled={loading}
                className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
              >
                <option value="">Auto-detect from question</option>
                {numericColumns.map((col) => (
                  <option key={col} value={col}>
                    {col}
                  </option>
                ))}
              </select>
            ) : (
              <input
                type="text"
                value={metricColumn}
                onChange={(event) => setMetricColumn(event.target.value)}
                placeholder="Example: Profit or Sales"
                disabled={loading}
                className="w-full rounded-xl border border-slate-300 px-4 py-3 text-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
              />
            )}
          </div>
        </div>

        {/* QUESTION INPUT */}
        <div className="mt-6">
          <label className="mb-2 block text-sm font-semibold text-slate-700">
            {conversationTurns.length > 0
              ? "Ask a Follow-Up Business Question"
              : "Ask Your Business Question"}
          </label>
          <textarea
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder={
              conversationTurns.length > 0
                ? "Follow-up example: Based on that, what actions should we prioritize first?"
                : "Example: Analyze total sales and profit by category. Why did profit drop and what actions do you recommend?"
            }
            rows={4}
            maxLength={2000}
            disabled={loading}
            className="w-full resize-y rounded-xl border border-slate-300 px-4 py-3 text-sm leading-6 outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-100"
          />
          <div className="mt-1 text-right text-xs text-slate-400">
            {question.length}/2000 characters
          </div>
        </div>

        {/* LLM CONFIGURATION */}
        <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-4">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="rounded-lg bg-violet-100 p-2 text-violet-700">
                <BrainCircuit size={20} />
              </div>
              <div>
                <p className="text-sm font-semibold text-slate-800">
                  Enable LLM-powered agents
                </p>
                <p className="mt-0.5 text-xs text-slate-500">
                  Activates Groq LLM narrative explanations, tool calling, and natural-language SQL queries.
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
        </div>

        {/* RUN BUTTON */}
        <div className="mt-6 flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={handleRunAnalysis}
            disabled={loading || !selectedDatasetId || !question.trim()}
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
                {conversationTurns.length > 0 ? "Send Follow-Up" : "Run AI Analysis"}
              </>
            )}
          </button>

          <button
            type="button"
            onClick={handleNewConversation}
            disabled={loading}
            className="rounded-xl border border-slate-300 px-5 py-3 text-sm font-semibold text-slate-600 hover:bg-slate-50 disabled:opacity-50"
          >
            Reset Session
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

      {/* CONVERSATION TIMELINE */}
      {conversationTurns.length > 1 && (
        <div className="rounded-2xl border border-slate-200 bg-white p-5">
          <h3 className="mb-3 text-sm font-bold text-slate-800">
            Conversation Context ({conversationTurns.length} turns)
          </h3>
          <div className="space-y-2">
            {conversationTurns.map((turn, idx) => (
              <div
                key={idx}
                className="flex items-center justify-between rounded-xl bg-slate-50 px-4 py-2.5 text-xs"
              >
                <span className="font-medium text-slate-700">
                  {idx + 1}. {turn.question}
                </span>
                <span className="shrink-0 text-slate-400">{turn.timestamp}</span>
              </div>
            ))}
          </div>
        </div>
      )}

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
                Supervisor is routing your question to specialist agents...
              </p>
            </div>
          </div>
        </div>
      )}

      {/* ANALYSIS RESPONSE */}
      {response && (
        <div className="space-y-5">
          {/* RESPONSE HEADER + EXPORT */}
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <Sparkles size={21} className="text-indigo-600" />
                <h3 className="text-lg font-bold text-slate-900">
                  AI Analysis Report
                </h3>
                <span
                  className={
                    response.status === "success"
                      ? "rounded-full bg-green-100 px-3 py-1 text-xs font-semibold text-green-700"
                      : response.status === "partial"
                        ? "rounded-full bg-amber-100 px-3 py-1 text-xs font-semibold text-amber-700"
                        : "rounded-full bg-red-100 px-3 py-1 text-xs font-semibold text-red-700"
                  }
                >
                  {String(response.status || "unknown").toUpperCase()}
                </span>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                {response.execution_time_seconds !== undefined && (
                  <span className="inline-flex items-center gap-1 rounded-lg bg-slate-100 px-3 py-1.5 text-xs font-medium text-slate-600">
                    <Clock size={13} />
                    {response.execution_time_seconds}s
                  </span>
                )}
                <a
                  href={getExportUrl(response.dataset_id, "pdf")}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  <FileDown size={14} className="text-indigo-600" />
                  Export PDF
                </a>
                <a
                  href={getExportUrl(response.dataset_id, "excel")}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  <FileDown size={14} className="text-emerald-600" />
                  Export Excel
                </a>
              </div>
            </div>

            <p className="mt-3 text-sm text-slate-500">
              <strong>Dataset:</strong> {response.dataset_name} ·{" "}
              <strong>Question:</strong> {response.question}
            </p>
          </div>

          {/* EXECUTION KPI BAR */}
          {response.dataset_overview && (
            <div className="grid gap-4 sm:grid-cols-4">
              <div className="rounded-xl border border-slate-200 bg-white p-4">
                <p className="text-xs font-semibold uppercase text-slate-400">Rows</p>
                <p className="mt-1 text-2xl font-bold text-slate-900">
                  {Number(response.dataset_overview.rows || 0).toLocaleString()}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-white p-4">
                <p className="text-xs font-semibold uppercase text-slate-400">Columns</p>
                <p className="mt-1 text-2xl font-bold text-slate-900">
                  {response.dataset_overview.columns}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-white p-4">
                <p className="text-xs font-semibold uppercase text-slate-400">
                  Agents Executed
                </p>
                <p className="mt-1 text-2xl font-bold text-emerald-600">
                  {response.executed_agents?.length || 0}
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-white p-4">
                <p className="text-xs font-semibold uppercase text-slate-400">
                  Recommendations
                </p>
                <p className="mt-1 text-2xl font-bold text-indigo-600">
                  {recommendations.length}
                </p>
              </div>
            </div>
          )}

          {/* STRUCTURED RECOMMENDATIONS & RISKS */}
          {(recommendations.length > 0 || risks.length > 0) && (
            <div className="grid gap-5 lg:grid-cols-2">
              <div className="rounded-2xl border border-slate-200 bg-white p-6">
                <h3 className="mb-4 flex items-center gap-2 font-bold text-slate-900">
                  <TrendingUp size={19} className="text-emerald-600" />
                  Business Recommendations
                </h3>
                {recommendations.length === 0 ? (
                  <p className="text-sm text-slate-400">
                    No recommendations generated.
                  </p>
                ) : (
                  <div className="space-y-3">
                    {recommendations.map((rec, idx) => (
                      <div
                        key={idx}
                        className="rounded-xl border border-slate-100 bg-slate-50 p-4"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <PriorityBadge priority={rec.priority} />
                          {rec.basis && (
                            <span className="text-[11px] text-slate-400">
                              Basis: {rec.basis}
                            </span>
                          )}
                        </div>
                        <p className="mt-2 text-sm font-medium text-slate-800">
                          {rec.action}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-6">
                <h3 className="mb-4 flex items-center gap-2 font-bold text-slate-900">
                  <ShieldAlert size={19} className="text-amber-600" />
                  Identified Business Risks
                </h3>
                {risks.length === 0 ? (
                  <p className="text-sm text-slate-500">
                    No critical risks detected in this analysis.
                  </p>
                ) : (
                  <div className="space-y-3">
                    {risks.map((item, idx) => (
                      <div
                        key={idx}
                        className="rounded-xl border border-amber-100 bg-amber-50/70 p-4"
                      >
                        <p className="text-sm font-semibold text-amber-900">
                          {item.risk}
                        </p>
                        {item.reason && (
                          <p className="mt-1 text-xs text-amber-700">
                            {item.reason}
                          </p>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* ROOT CAUSE INSIGHTS */}
          {rootCause?.status === "success" && (
            <div className="rounded-2xl border border-slate-200 bg-white p-6">
              <h3 className="mb-3 font-bold text-slate-900">
                Root Cause Insights ({rootCause.metric_column})
              </h3>
              <div className="grid gap-3 sm:grid-cols-4">
                <div className="rounded-xl bg-slate-50 p-3">
                  <p className="text-xs text-slate-500">Total</p>
                  <p className="text-lg font-bold text-slate-900">
                    {Number(rootCause.summary?.total || 0).toLocaleString(undefined, {
                      maximumFractionDigits: 2,
                    })}
                  </p>
                </div>
                <div className="rounded-xl bg-slate-50 p-3">
                  <p className="text-xs text-slate-500">Average</p>
                  <p className="text-lg font-bold text-slate-900">
                    {Number(rootCause.summary?.mean || 0).toLocaleString(undefined, {
                      maximumFractionDigits: 2,
                    })}
                  </p>
                </div>
                <div className="rounded-xl bg-slate-50 p-3">
                  <p className="text-xs text-slate-500">Anomalies Found</p>
                  <p className="text-lg font-bold text-amber-600">
                    {rootCause.anomalies?.count ?? 0}
                  </p>
                </div>
                <div className="rounded-xl bg-slate-50 p-3">
                  <p className="text-xs text-slate-500">Groups Compared</p>
                  <p className="text-lg font-bold text-indigo-600">
                    {rootCause.group_comparisons?.length ?? 0}
                  </p>
                </div>
              </div>

              {rootCause.observations?.length > 0 && (
                <ul className="mt-4 list-disc space-y-1.5 pl-5 text-sm text-slate-700">
                  {rootCause.observations.map((obs, idx) => (
                    <li key={idx}>{obs}</li>
                  ))}
                </ul>
              )}
            </div>
          )}

          {/* ML PREDICTION SUMMARY */}
          {mlResult && (
            <div className="rounded-2xl border border-slate-200 bg-white p-6">
              <h3 className="mb-3 font-bold text-slate-900">
                ML Prediction Agent
              </h3>
              {mlResult.status === "success" ? (
                <div className="grid gap-3 sm:grid-cols-4">
                  <div className="rounded-xl bg-slate-50 p-3">
                    <p className="text-xs text-slate-500">Target</p>
                    <p className="font-bold text-slate-900">{mlResult.target_column}</p>
                  </div>
                  <div className="rounded-xl bg-slate-50 p-3">
                    <p className="text-xs text-slate-500">Task / Model</p>
                    <p className="font-bold text-slate-900">{mlResult.task_type}</p>
                  </div>
                  {Object.entries(mlResult.metrics || {})
                    .filter(([, v]) => typeof v !== "object")
                    .slice(0, 2)
                    .map(([k, v]) => (
                      <div key={k} className="rounded-xl bg-slate-50 p-3">
                        <p className="text-xs text-slate-500">{k.toUpperCase()}</p>
                        <p className="font-bold text-indigo-600">{String(v)}</p>
                      </div>
                    ))}
                </div>
              ) : (
                <p className="text-sm text-slate-600">
                  {mlResult.message || "Visit the ML Predictions page to configure target columns and train models."}
                </p>
              )}
            </div>
          )}

          {/* GENERATED CHARTS PREVIEW */}
          {generatedCharts.length > 0 && (
            <div className="rounded-2xl border border-slate-200 bg-white p-6">
              <div className="mb-4 flex items-center gap-2">
                <ImageIcon size={20} className="text-indigo-600" />
                <h3 className="font-bold text-slate-900">
                  Generated Visualizations ({generatedCharts.length})
                </h3>
              </div>
              <div className="grid gap-4 md:grid-cols-2">
                {generatedCharts.slice(0, 4).map((chart, idx) => (
                  <div
                    key={idx}
                    className="overflow-hidden rounded-xl border border-slate-200"
                  >
                    <div className="border-b border-slate-100 bg-slate-50 px-4 py-2.5 text-xs font-semibold text-slate-700">
                      {formatAgentName(chart.chart_name)}
                    </div>
                    <img
                      src={getEdaChartUrl(response.dataset_id, chart.file_path)}
                      alt={chart.chart_name}
                      className="max-h-72 w-full object-contain p-2"
                    />
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* FINAL ANSWER */}
          <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
            <div className="mb-4 flex items-center gap-2">
              <Bot size={21} className="text-indigo-600" />
              <h3 className="text-lg font-bold text-slate-900">
                Complete Executive Narrative
              </h3>
            </div>
            <div className="whitespace-pre-wrap break-words text-sm leading-7 text-slate-700">
              {response.answer || "No final answer was generated."}
            </div>
          </div>

          {/* AGENT EXECUTION DETAILS */}
          <div className="rounded-2xl border border-slate-200 bg-white p-6">
            <div className="mb-4 flex items-center gap-2">
              <Cpu size={20} className="text-indigo-600" />
              <h3 className="text-lg font-bold text-slate-900">
                Agent Execution Details
              </h3>
            </div>

            <div className="grid gap-4 md:grid-cols-3">
              <div className="rounded-xl bg-slate-50 p-4">
                <p className="mb-3 text-sm font-semibold text-slate-700">
                  Selected Agents
                </p>
                {response.selected_agents?.length > 0 ? (
                  response.selected_agents.map((agent) => (
                    <div
                      key={agent}
                      className="mb-2 flex items-center gap-2 text-sm text-slate-600"
                    >
                      <BrainCircuit size={15} className="text-indigo-500" />
                      {formatAgentName(agent)}
                    </div>
                  ))
                ) : (
                  <p className="text-sm text-slate-400">No agents selected.</p>
                )}
              </div>

              <div className="rounded-xl bg-slate-50 p-4">
                <p className="mb-3 text-sm font-semibold text-slate-700">
                  Executed Agents
                </p>
                {response.executed_agents?.length > 0 ? (
                  response.executed_agents.map((agent) => (
                    <div
                      key={agent}
                      className="mb-2 flex items-center gap-2 text-sm text-slate-600"
                    >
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

              <div className="rounded-xl bg-slate-50 p-4">
                <p className="mb-3 text-sm font-semibold text-slate-700">
                  Skipped Agents
                </p>
                {response.skipped_agents?.length > 0 ? (
                  response.skipped_agents.map((item, idx) => (
                    <div key={idx} className="mb-2 text-xs text-slate-600">
                      <div className="flex items-center gap-1.5 font-semibold text-amber-700">
                        <SkipForward size={14} />
                        {formatAgentName(item.agent || item)}
                      </div>
                      {item.reason && (
                        <p className="ml-5 text-slate-500">{item.reason}</p>
                      )}
                    </div>
                  ))
                ) : (
                  <p className="text-sm text-slate-400">None skipped.</p>
                )}
              </div>
            </div>
          </div>

          {/* RAW AGENT RESULTS COLLAPSIBLE */}
          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white">
            <button
              type="button"
              onClick={() => setShowAgentResults(!showAgentResults)}
              className="flex w-full items-center justify-between p-5 text-left"
            >
              <div>
                <h3 className="font-bold text-slate-900">
                  Technical Agent Payloads (JSON)
                </h3>
                <p className="mt-1 text-xs text-slate-500">
                  Inspect raw structured outputs returned by each agent.
                </p>
              </div>
              {showAgentResults ? <ChevronUp size={20} /> : <ChevronDown size={20} />}
            </button>

            {showAgentResults && (
              <div className="space-y-4 border-t border-slate-200 p-5">
                {Object.entries(response.agent_results || {}).map(([agent, result]) => (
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
                        This agent did not run for this question.
                      </p>
                    )}
                  </div>
                ))}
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
