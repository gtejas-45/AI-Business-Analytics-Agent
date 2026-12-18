import { useEffect, useState } from "react";
import {
  AlertCircle,
  Bot,
  BrainCircuit,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Clock,
  Cpu,
  Database,
  FileDown,
  Image as ImageIcon,
  Lightbulb,
  Loader2,
  MessageSquarePlus,
  Send,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  TrendingUp,
} from "lucide-react";

import {
  getDatasetColumns,
  getEdaChartUrl,
  getExportUrl,
  runAIAnalysis,
} from "../services/api";

const suggestedQuestions = [
  "Summarize the dataset and highlight key metrics.",
  "Which category or group has the highest total and average?",
  "How many missing values or anomalies exist in this dataset?",
  "What are the strongest correlations and drivers? Recommend actions.",
  "Generate charts and compare performance across segments.",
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
      ? "bg-red-100 text-red-700 dark:bg-red-950 dark:text-red-300"
      : p === "low"
        ? "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300"
        : "bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300";

  return (
    <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${cls}`}>
      {priority || "Medium"} Priority
    </span>
  );
}

function AIAnalyst({
  datasets = [],
  selectedDatasetId: globalDatasetId = "",
  defaultUseLlm = false,
}) {
  const [manualDatasetId, setManualDatasetId] = useState("");
  const selectedDatasetId =
    manualDatasetId ||
    globalDatasetId ||
    (datasets[0]?.dataset_id || datasets[0]?.id || "");

  const [columnsState, setColumnsState] = useState({ id: "", data: null });
  const [question, setQuestion] = useState("");
  const [metricColumn, setMetricColumn] = useState("");
  const [enableLLM, setEnableLLM] = useState(defaultUseLlm);

  const [loading, setLoading] = useState(false);
  const [response, setResponse] = useState(null);
  const [conversationTurns, setConversationTurns] = useState([]);
  const [error, setError] = useState("");
  const [showDetails, setShowDetails] = useState(false);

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

  async function handleRunAnalysis(customQuestion = null) {
    const qText = (customQuestion ?? question).trim();
    if (!selectedDatasetId) {
      setError("Please select a dataset first.");
      return;
    }
    if (!qText) {
      setError("Please enter a question about your dataset.");
      return;
    }

    try {
      setLoading(true);
      setError("");

      const result = await runAIAnalysis(selectedDatasetId, {
        question: qText,
        enable_llm_agents: enableLLM,
        metric_column: metricColumn.trim() || null,
        semantic_mapping: {},
        conversation_history: conversationTurns.map((turn) => ({
          question: turn.question,
          answer: turn.directAnswer || turn.answer,
        })),
      });

      const direct = result.direct_answer || result.answer || "Analysis completed.";
      setResponse(result);
      setConversationTurns((prev) => [
        ...prev,
        {
          question: qText,
          directAnswer: direct,
          answer: result.answer,
          llmMode: result.llm_mode,
          fallbackReason: result.fallback_reason,
          executedAgents: result.executed_agents || [],
          executionTime: result.execution_time_seconds,
          timestamp: new Date().toLocaleTimeString(),
        },
      ]);
      setQuestion("");
    } catch (err) {
      const detail = err.response?.data?.detail;
      if (typeof detail === "string") {
        setError(detail);
      } else if (detail) {
        setError(JSON.stringify(detail, null, 2));
      } else {
        setError("Unable to complete AI analysis. Check that the backend server is running.");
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
  const visualizationResult = response?.agent_results?.visualization;
  const recommendations = decisionSupport?.recommendations || [];
  const risks = decisionSupport?.risks || [];
  const generatedCharts = visualizationResult?.charts || [];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <div className="rounded-xl bg-indigo-100 p-2 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
              <Bot size={24} />
            </div>
            <h2 className="text-2xl font-bold text-slate-900 dark:text-white">
              AI Business Analyst Chatbot
            </h2>
          </div>
          <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
            Ask questions about your active dataset and receive direct, accurate answers grounded
            strictly in your data—never external guesswork.
          </p>
        </div>

        <div className="flex items-center gap-3">
          {conversationTurns.length > 0 && (
            <button
              type="button"
              onClick={handleNewConversation}
              disabled={loading}
              className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
            >
              <MessageSquarePlus size={16} />
              New Chat ({conversationTurns.length})
            </button>
          )}
        </div>
      </div>

      {/* Dataset & LLM Mode Selector */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="grid gap-4 md:grid-cols-3">
          <div>
            <label className="mb-1.5 flex items-center gap-1.5 text-xs font-semibold uppercase text-slate-500">
              <Database size={13} />
              Active Dataset
            </label>
            <select
              value={selectedDatasetId}
              onChange={(e) => {
                setManualDatasetId(e.target.value);
                setMetricColumn("");
                setResponse(null);
                setConversationTurns([]);
                setError("");
              }}
              disabled={loading}
              className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm outline-none focus:border-indigo-500 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            >
              <option value="">Select dataset</option>
              {datasets.map((d) => {
                const id = d.dataset_id || d.id;
                return (
                  <option key={id} value={id}>
                    {d.filename || d.name} ({d.rows ?? "?"} rows)
                  </option>
                );
              })}
            </select>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase text-slate-500">
              Focus Metric (Optional)
            </label>
            <select
              value={metricColumn}
              onChange={(e) => setMetricColumn(e.target.value)}
              disabled={loading || numericColumns.length === 0}
              className="w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm outline-none focus:border-indigo-500 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
            >
              <option value="">Auto-detect from question</option>
              {numericColumns.map((col) => (
                <option key={col} value={col}>{col}</option>
              ))}
            </select>
          </div>

          <div className="flex items-end">
            <label className="flex w-full cursor-pointer items-center justify-between rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 dark:border-slate-700 dark:bg-slate-800/60">
              <div className="flex items-center gap-2">
                <BrainCircuit size={18} className="text-violet-600 dark:text-violet-400" />
                <div>
                  <p className="text-xs font-bold text-slate-800 dark:text-slate-100">
                    Require Groq AI (LLM)
                  </p>
                  <p className="text-[10px] text-slate-500 dark:text-slate-400">
                    {enableLLM ? "Groq AI ON (auto-fallback if limited)" : "Fast Dataset Q&A Engine"}
                  </p>
                </div>
              </div>
              <input
                type="checkbox"
                checked={enableLLM}
                onChange={(e) => setEnableLLM(e.target.checked)}
                disabled={loading}
                className="h-4 w-4 accent-indigo-600"
              />
            </label>
          </div>
        </div>

        {selectedDataset && columnsInfo?.columns && (
          <p className="mt-3 text-xs text-slate-500 dark:text-slate-400">
            <strong>Available columns:</strong> {columnsInfo.columns.slice(0, 14).join(", ")}
            {columnsInfo.columns.length > 14 ? ` (+${columnsInfo.columns.length - 14} more)` : ""}
          </p>
        )}
      </div>

      {/* Chat Conversation Stream */}
      {conversationTurns.length > 0 && (
        <div className="space-y-4">
          {conversationTurns.map((turn, idx) => (
            <div key={idx} className="space-y-3">
              {/* User Bubble */}
              <div className="flex justify-end">
                <div className="max-w-2xl rounded-2xl rounded-tr-sm bg-indigo-600 px-5 py-3 text-sm text-white shadow-sm">
                  <p className="font-medium">{turn.question}</p>
                </div>
              </div>

              {/* Direct Assistant Answer Bubble */}
              <div className="rounded-2xl rounded-tl-sm border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Sparkles size={16} className="text-indigo-600 dark:text-indigo-400" />
                    <span className="text-xs font-bold uppercase tracking-wide text-indigo-600 dark:text-indigo-400">
                      Direct Answer from Dataset
                    </span>
                    <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                      {turn.llmMode === "groq_ai"
                        ? "Groq AI"
                        : turn.llmMode === "default_fallback"
                          ? "Built-in Fallback"
                          : "Dataset Q&A Engine"}
                    </span>
                  </div>
                  <div className="flex items-center gap-2 text-[11px] text-slate-400">
                    {turn.executionTime !== undefined && (
                      <span className="inline-flex items-center gap-1">
                        <Clock size={12} /> {turn.executionTime}s
                      </span>
                    )}
                    <span>{turn.timestamp}</span>
                  </div>
                </div>

                {turn.fallbackReason && (
                  <div className="mb-3 flex items-center gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-300">
                    <ShieldCheck size={14} />
                    <span>{turn.fallbackReason}</span>
                  </div>
                )}

                <div className="whitespace-pre-wrap break-words text-sm leading-7 text-slate-800 dark:text-slate-200">
                  {turn.directAnswer}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Question Input Box */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <label className="mb-2 block text-sm font-semibold text-slate-700 dark:text-slate-300">
          {conversationTurns.length > 0 ? "Ask a Follow-Up Question" : "Ask a Question About Your Dataset"}
        </label>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <textarea
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                handleRunAnalysis();
              }
            }}
            placeholder="e.g. Which region has the highest total sales? or What is the average profit?"
            rows={2}
            maxLength={2000}
            disabled={loading}
            className="w-full resize-y rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-500 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
          />
          <button
            type="button"
            onClick={() => handleRunAnalysis()}
            disabled={loading || !selectedDatasetId || !question.trim()}
            className="inline-flex shrink-0 items-center justify-center gap-2 rounded-xl bg-indigo-600 px-6 py-3.5 text-sm font-semibold text-white shadow-sm hover:bg-indigo-700 disabled:opacity-50"
          >
            {loading ? <Loader2 size={18} className="animate-spin" /> : <Send size={17} />}
            {loading ? "Thinking..." : "Ask"}
          </button>
        </div>

        {/* Suggested Prompts */}
        <div className="mt-4">
          <p className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-slate-500">
            <Lightbulb size={14} className="text-amber-500" />
            Quick Questions
          </p>
          <div className="flex flex-wrap gap-2">
            {suggestedQuestions.map((item, idx) => (
              <button
                key={idx}
                type="button"
                disabled={loading}
                onClick={() => setQuestion(item)}
                className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs text-slate-600 hover:border-indigo-300 hover:bg-indigo-50 hover:text-indigo-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
              >
                {item}
              </button>
            ))}
          </div>
        </div>
      </div>

      {error && (
        <div className="flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300">
          <AlertCircle size={19} className="mt-0.5 shrink-0" />
          <pre className="whitespace-pre-wrap break-words font-sans">{error}</pre>
        </div>
      )}

      {/* Supporting Evidence & Multi-Agent Details */}
      {response && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
            <button
              type="button"
              onClick={() => setShowDetails(!showDetails)}
              className="inline-flex items-center gap-2 text-sm font-bold text-slate-800 dark:text-white"
            >
              <Cpu size={17} className="text-indigo-600" />
              Supporting Evidence, Recommendations & Executed Agents ({response.executed_agents?.length || 0})
              {showDetails ? <ChevronUp size={17} /> : <ChevronDown size={17} />}
            </button>

            <div className="flex gap-2">
              <a
                href={getExportUrl(response.dataset_id, "pdf")}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200"
              >
                <FileDown size={14} className="text-indigo-600" />
                Export PDF
              </a>
              <a
                href={getExportUrl(response.dataset_id, "excel")}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200"
              >
                <FileDown size={14} className="text-emerald-600" />
                Export Excel
              </a>
            </div>
          </div>

          {showDetails && (
            <div className="space-y-5">
              {(recommendations.length > 0 || risks.length > 0) && (
                <div className="grid gap-5 lg:grid-cols-2">
                  <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
                    <h4 className="mb-3 flex items-center gap-2 font-bold">
                      <TrendingUp size={18} className="text-emerald-600" />
                      Recommendations
                    </h4>
                    <div className="space-y-2.5">
                      {recommendations.map((rec, i) => (
                        <div key={i} className="rounded-xl bg-slate-50 p-3 dark:bg-slate-800/50">
                          <PriorityBadge priority={rec.priority} />
                          <p className="mt-1.5 text-xs font-medium">{rec.action}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                  <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
                    <h4 className="mb-3 flex items-center gap-2 font-bold">
                      <ShieldAlert size={18} className="text-amber-600" />
                      Risks Identified
                    </h4>
                    {risks.length === 0 ? (
                      <p className="text-xs text-slate-400">No critical risks flagged.</p>
                    ) : (
                      <div className="space-y-2.5">
                        {risks.map((rk, i) => (
                          <div key={i} className="rounded-xl bg-amber-50/70 p-3 text-xs dark:bg-amber-950/30">
                            <p className="font-semibold text-amber-900 dark:text-amber-300">{rk.risk}</p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              )}

              {rootCause?.status === "success" && (
                <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
                  <h4 className="mb-2 font-bold">Root Cause Observations ({rootCause.metric_column})</h4>
                  <ul className="list-disc space-y-1 pl-5 text-xs text-slate-600 dark:text-slate-300">
                    {(rootCause.observations || []).map((obs, idx) => (
                      <li key={idx}>{obs}</li>
                    ))}
                  </ul>
                </div>
              )}

              {generatedCharts.length > 0 && (
                <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
                  <h4 className="mb-3 flex items-center gap-2 font-bold">
                    <ImageIcon size={18} className="text-indigo-600" />
                    Generated Charts ({generatedCharts.length})
                  </h4>
                  <div className="grid gap-4 md:grid-cols-2">
                    {generatedCharts.slice(0, 4).map((chart, idx) => (
                      <div
                        key={idx}
                        className="rounded-xl border border-slate-200 bg-white p-2 dark:border-slate-800"
                      >
                        <img
                          src={getEdaChartUrl(response.dataset_id, chart.file_path)}
                          alt={chart.chart_name}
                          className="max-h-64 w-full object-contain"
                        />
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
                <h4 className="mb-2 text-sm font-bold">Executed Agents</h4>
                <div className="flex flex-wrap gap-2">
                  {(response.executed_agents || []).map((ag) => (
                    <span
                      key={ag}
                      className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300"
                    >
                      <CheckCircle2 size={13} />
                      {formatAgentName(ag)}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default AIAnalyst;
