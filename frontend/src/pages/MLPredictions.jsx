import { useEffect, useState } from "react";
import {
  AlertCircle,
  BrainCircuit,
  CheckCircle2,
  GitCompare,
  Layers,
  Loader2,
  Play,
  ShieldAlert,
  Sparkles,
  Target,
  TrendingUp,
} from "lucide-react";

import {
  detectMlAnomalies,
  forecastMlMetric,
  getDatasetColumns,
  predictMlRecord,
  segmentMlData,
  suggestMlTask,
  trainMlModel,
} from "../services/api";

const REGRESSION_OPTIONS = [
  { value: "random_forest_regressor", label: "Random Forest Regressor" },
  { value: "gradient_boosting_regressor", label: "Gradient Boosting Regressor" },
  { value: "linear_regression", label: "Linear Regression" },
];

const CLASSIFICATION_OPTIONS = [
  { value: "random_forest_classifier", label: "Random Forest Classifier" },
  { value: "gradient_boosting_classifier", label: "Gradient Boosting Classifier" },
  { value: "logistic_regression", label: "Logistic Regression" },
];

function ForecastLineChart({ historical = [], forecast = [] }) {
  const combined = [
    ...historical.map((h) => ({ period: h.period, value: h.actual, isForecast: false })),
    ...forecast.map((f) => ({ period: f.period, value: f.predicted, isForecast: true })),
  ];

  if (combined.length < 2) return null;

  const width = 760;
  const height = 260;
  const pad = { top: 20, right: 24, bottom: 45, left: 65 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  const values = combined.map((d) => Number(d.value || 0));
  const minVal = Math.min(...values);
  const maxVal = Math.max(...values);
  const range = maxVal - minVal || 1;

  const coords = combined.map((d, idx) => {
    const x = pad.left + (idx / (combined.length - 1)) * plotW;
    const y = pad.top + plotH - ((d.value - minVal) / range) * plotH;
    return { ...d, x, y };
  });

  const histPoints = coords.filter((c) => !c.isForecast);
  const lastHist = histPoints[histPoints.length - 1];
  const forePoints = lastHist
    ? [lastHist, ...coords.filter((c) => c.isForecast)]
    : coords.filter((c) => c.isForecast);

  const histPath = histPoints.map((p, i) => `${i === 0 ? "M" : "L"}${p.x},${p.y}`).join(" ");
  const forePath = forePoints.map((p, i) => `${i === 0 ? "M" : "L"}${p.x},${p.y}`).join(" ");

  return (
    <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white p-4">
      <div className="mb-2 flex items-center gap-4 text-xs text-slate-600">
        <span className="flex items-center gap-1.5">
          <span className="inline-block h-0.5 w-5 bg-indigo-600" />
          Historical Actuals
        </span>
        <span className="flex items-center gap-1.5">
          <span className="inline-block h-0.5 w-5 border-b-2 border-dashed border-emerald-600" />
          Forecasted Future
        </span>
      </div>
      <svg viewBox={`0 0 ${width} ${height}`} className="w-full min-w-[540px]">
        {[0, 0.5, 1].map((ratio) => {
          const yVal = pad.top + plotH * (1 - ratio);
          const labelVal = minVal + range * ratio;
          return (
            <g key={ratio}>
              <line x1={pad.left} y1={yVal} x2={width - pad.right} y2={yVal} stroke="#E2E8F0" />
              <text x={pad.left - 8} y={yVal + 4} textAnchor="end" fontSize="10" fill="#64748B">
                {labelVal.toLocaleString(undefined, { maximumFractionDigits: 1 })}
              </text>
            </g>
          );
        })}

        {histPath && <path d={histPath} fill="none" stroke="#4F46E5" strokeWidth="2.5" />}
        {forePath && (
          <path
            d={forePath}
            fill="none"
            stroke="#059669"
            strokeWidth="2.5"
            strokeDasharray="6 4"
          />
        )}

        {coords.map((p, idx) => (
          <g key={idx}>
            <circle
              cx={p.x}
              cy={p.y}
              r="4"
              fill={p.isForecast ? "#059669" : "#4F46E5"}
            >
              <title>{`${p.period}: ${p.value.toLocaleString()}`}</title>
            </circle>
            {(idx === 0 || idx === coords.length - 1 || idx % Math.ceil(coords.length / 6) === 0) && (
              <text
                x={p.x}
                y={height - 14}
                textAnchor="middle"
                fontSize="10"
                fill="#64748B"
              >
                {p.period.slice(0, 7)}
              </text>
            )}
          </g>
        ))}
      </svg>
    </div>
  );
}

function MLPredictions({ datasets = [], selectedDatasetId: globalDatasetId = "" }) {
  const [manualDatasetId, setManualDatasetId] = useState("");
  const datasetId =
    manualDatasetId ||
    globalDatasetId ||
    (datasets[0]?.dataset_id || datasets[0]?.id || "");

  const [columnsState, setColumnsState] = useState({ id: "", data: null });
  const [activeTab, setActiveTab] = useState("train");

  // Train & Compare state
  const [targetColumn, setTargetColumn] = useState("");
  const [taskSuggestion, setTaskSuggestion] = useState(null);
  const [taskType, setTaskType] = useState("regression");
  const [modelName, setModelName] = useState("random_forest_regressor");
  const [compareAll, setCompareAll] = useState(true);
  const [trainResult, setTrainResult] = useState(null);

  // Live Prediction state
  const [predictInputs, setPredictInputs] = useState({});
  const [predictionOutput, setPredictionOutput] = useState(null);

  // Forecasting state
  const [dateColumn, setDateColumn] = useState("");
  const [metricColumn, setMetricColumn] = useState("");
  const [periods, setPeriods] = useState(6);
  const [forecastResult, setForecastResult] = useState(null);

  // Segmentation & Anomalies state
  const [nClusters, setNClusters] = useState(3);
  const [segmentResult, setSegmentResult] = useState(null);
  const [contamination, setContamination] = useState(0.05);
  const [anomalyResult, setAnomalyResult] = useState(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    if (!datasetId) return;

    getDatasetColumns(datasetId)
      .then((info) => {
        if (!active) return;
        setColumnsState({ id: datasetId, data: info });
        const numCols = info.detected_columns?.numerical || [];
        const dtCols = info.detected_columns?.datetime || [];
        if (numCols.length > 0) {
          setMetricColumn(numCols[0]);
        }
        if (dtCols.length > 0) {
          setDateColumn(dtCols[0]);
        }
      })
      .catch(() => {
        if (active) setColumnsState({ id: datasetId, data: null });
      });

    return () => {
      active = false;
    };
  }, [datasetId]);

  const columnsInfo = columnsState.id === datasetId ? columnsState.data : null;

  function handleDatasetChange(newId) {
    setManualDatasetId(newId);
    setTrainResult(null);
    setPredictionOutput(null);
    setForecastResult(null);
    setSegmentResult(null);
    setAnomalyResult(null);
    setTaskSuggestion(null);
    setTargetColumn("");
    setError("");
  }

  async function handleTargetChange(col) {
    setTargetColumn(col);
    setTaskSuggestion(null);
    setTrainResult(null);
    setError("");
    if (!col || !datasetId) return;

    try {
      const suggestion = await suggestMlTask(datasetId, col);
      setTaskSuggestion(suggestion);
      const suggested = suggestion.suggested_task_type || "regression";
      setTaskType(suggested);
      setModelName(
        suggested === "classification"
          ? "random_forest_classifier"
          : "random_forest_regressor"
      );
    } catch (err) {
      setError(err.response?.data?.detail || "Could not analyze target column.");
    }
  }

  async function handleTrainModel() {
    if (!datasetId || !targetColumn) {
      setError("Please select a dataset and target column.");
      return;
    }
    try {
      setLoading(true);
      setError("");
      setPredictionOutput(null);
      const res = await trainMlModel(datasetId, {
        target_column: targetColumn,
        task_type: taskType,
        model_name: compareAll ? null : modelName,
        compare_all: compareAll,
      });
      const trained = res.result;
      setTrainResult(trained);

      // Prepare live prediction defaults from sample values
      const defaults = {};
      const samples = columnsInfo?.sample_values || {};
      (trained.feature_columns || []).forEach((feat) => {
        const s = samples[feat];
        defaults[feat] = s && s.length > 0 ? String(s[0]) : "";
      });
      setPredictInputs(defaults);
    } catch (err) {
      setError(err.response?.data?.detail || "Model training failed.");
    } finally {
      setLoading(false);
    }
  }

  async function handlePredictSingle() {
    if (!trainResult) return;
    try {
      setLoading(true);
      setError("");
      const parsedInput = {};
      const numCols = new Set(columnsInfo?.detected_columns?.numerical || []);
      Object.entries(predictInputs).forEach(([k, v]) => {
        if (numCols.has(k) && v !== "") {
          const num = Number(v);
          parsedInput[k] = Number.isNaN(num) ? v : num;
        } else {
          parsedInput[k] = v;
        }
      });

      const res = await predictMlRecord(datasetId, {
        model_name: trainResult.model_name,
        input_data: parsedInput,
      });
      setPredictionOutput(res);
    } catch (err) {
      setError(err.response?.data?.detail || "Prediction failed.");
    } finally {
      setLoading(false);
    }
  }

  async function handleRunForecast() {
    if (!datasetId || !dateColumn || !metricColumn) {
      setError("Please select both a date column and a numeric metric column.");
      return;
    }
    try {
      setLoading(true);
      setError("");
      const res = await forecastMlMetric(datasetId, {
        date_column: dateColumn,
        metric_column: metricColumn,
        periods: Number(periods),
      });
      setForecastResult(res.result);
    } catch (err) {
      setError(err.response?.data?.detail || "Forecasting failed.");
    } finally {
      setLoading(false);
    }
  }

  async function handleRunSegmentation() {
    if (!datasetId) return;
    try {
      setLoading(true);
      setError("");
      const res = await segmentMlData(datasetId, {
        n_clusters: Number(nClusters),
      });
      setSegmentResult(res.result);
    } catch (err) {
      setError(err.response?.data?.detail || "Segmentation failed.");
    } finally {
      setLoading(false);
    }
  }

  async function handleRunAnomalies() {
    if (!datasetId) return;
    try {
      setLoading(true);
      setError("");
      const res = await detectMlAnomalies(datasetId, {
        contamination: Number(contamination),
      });
      setAnomalyResult(res.result);
    } catch (err) {
      setError(err.response?.data?.detail || "Anomaly detection failed.");
    } finally {
      setLoading(false);
    }
  }

  const allColumns = columnsInfo?.columns || [];
  const numColumns = columnsInfo?.detected_columns?.numerical || [];
  const dtColumns = columnsInfo?.detected_columns?.datetime || [];
  const modelOptions =
    taskType === "classification" ? CLASSIFICATION_OPTIONS : REGRESSION_OPTIONS;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900">
            Machine Learning & Predictive Analytics
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Train & compare ML models, run real-time predictions, forecast metrics,
            segment records, and detect anomalies.
          </p>
        </div>
      </div>

      {/* Dataset selector */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5">
        <label className="mb-2 block text-sm font-semibold text-slate-700">
          Select Active Dataset
        </label>
        <select
          value={datasetId}
          onChange={(e) => handleDatasetChange(e.target.value)}
          disabled={loading}
          className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-500"
        >
          <option value="">Choose a dataset</option>
          {datasets.map((d) => {
            const id = d.dataset_id || d.id;
            return (
              <option key={id} value={id}>
                {d.filename || d.name} ({d.rows} rows · {d.columns} cols)
              </option>
            );
          })}
        </select>
      </div>

      {/* Navigation Tabs */}
      <div className="flex flex-wrap gap-2">
        {[
          { id: "train", label: "Train & Compare Models", icon: BrainCircuit },
          { id: "predict", label: "Live Prediction", icon: Target },
          { id: "forecast", label: "Time-Series Forecasting", icon: TrendingUp },
          { id: "segments", label: "Segmentation & Anomalies", icon: Layers },
        ].map((tab) => {
          const Icon = tab.icon;
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => {
                setActiveTab(tab.id);
                setError("");
              }}
              className={`inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold transition ${
                active
                  ? "bg-indigo-600 text-white shadow-sm"
                  : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
              }`}
            >
              <Icon size={16} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          <AlertCircle size={18} className="shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* TAB 1: TRAIN & COMPARE MODELS */}
      {activeTab === "train" && (
        <div className="space-y-6">
          <div className="rounded-2xl border border-slate-200 bg-white p-6 space-y-5">
            <div className="grid gap-5 md:grid-cols-3">
              <div>
                <label className="mb-2 block text-sm font-semibold text-slate-700">
                  Target Column (To Predict)
                </label>
                <select
                  value={targetColumn}
                  onChange={(e) => handleTargetChange(e.target.value)}
                  disabled={!datasetId || loading}
                  className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-500"
                >
                  <option value="">Select target column</option>
                  {allColumns.map((col) => (
                    <option key={col} value={col}>
                      {col}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="mb-2 block text-sm font-semibold text-slate-700">
                  ML Task Type
                </label>
                <select
                  value={taskType}
                  onChange={(e) => {
                    const next = e.target.value;
                    setTaskType(next);
                    setModelName(
                      next === "classification"
                        ? "random_forest_classifier"
                        : "random_forest_regressor"
                    );
                  }}
                  disabled={loading}
                  className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-500"
                >
                  <option value="regression">Regression (Numeric)</option>
                  <option value="classification">Classification (Category)</option>
                </select>
              </div>

              <div>
                <label className="mb-2 block text-sm font-semibold text-slate-700">
                  Model Selection
                </label>
                <select
                  value={modelName}
                  onChange={(e) => setModelName(e.target.value)}
                  disabled={loading || compareAll}
                  className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-500 disabled:bg-slate-100"
                >
                  {modelOptions.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {taskSuggestion && (
              <div className="rounded-xl border border-indigo-100 bg-indigo-50 px-4 py-3 text-xs text-indigo-800">
                <strong>Auto-Detected Suggestion:</strong>{" "}
                {taskSuggestion.suggested_task_type.toUpperCase()} —{" "}
                {taskSuggestion.reason} ({taskSuggestion.unique_values} unique values)
              </div>
            )}

            <div className="flex flex-wrap items-center justify-between gap-4">
              <label className="flex cursor-pointer items-center gap-2 text-sm text-slate-700">
                <input
                  type="checkbox"
                  checked={compareAll}
                  onChange={(e) => setCompareAll(e.target.checked)}
                  className="h-4 w-4 accent-indigo-600"
                />
                <GitCompare size={16} className="text-indigo-600" />
                <span className="font-medium">
                  Compare all 3 algorithms & auto-select the best model
                </span>
              </label>

              <button
                type="button"
                onClick={handleTrainModel}
                disabled={loading || !datasetId || !targetColumn}
                className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-6 py-3 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
              >
                {loading ? (
                  <>
                    <Loader2 size={17} className="animate-spin" />
                    Training Models...
                  </>
                ) : (
                  <>
                    <Play size={17} />
                    Train & Evaluate
                  </>
                )}
              </button>
            </div>
          </div>

          {trainResult && (
            <div className="space-y-6">
              {/* Metrics Summary */}
              <div className="rounded-2xl border border-emerald-200 bg-emerald-50/40 p-6">
                <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <CheckCircle2 size={20} className="text-emerald-600" />
                    <h3 className="font-bold text-slate-900">
                      Best Trained Model: {trainResult.model_name.replaceAll("_", " ").toUpperCase()}
                    </h3>
                  </div>
                  <span className="text-xs text-slate-500">
                    Train rows: {trainResult.training_rows} · Test rows: {trainResult.testing_rows}
                  </span>
                </div>

                <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                  {Object.entries(trainResult.metrics || {})
                    .filter(([, v]) => typeof v !== "object")
                    .map(([metricKey, metricVal]) => (
                      <div
                        key={metricKey}
                        className="rounded-xl border border-slate-200 bg-white p-4"
                      >
                        <p className="text-xs font-semibold uppercase text-slate-400">
                          {metricKey.replaceAll("_", " ")}
                        </p>
                        <p className="mt-1 text-2xl font-bold text-slate-900">
                          {metricVal}
                        </p>
                      </div>
                    ))}
                </div>
              </div>

              {/* Model Comparison Table */}
              {trainResult.model_comparison?.length > 0 && (
                <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white">
                  <div className="border-b border-slate-200 p-5">
                    <h3 className="font-bold text-slate-900">
                      Model Performance Comparison
                    </h3>
                    <p className="mt-1 text-xs text-slate-500">
                      Ranked by {trainResult.task_type === "regression" ? "R² Score" : "Weighted F1 Score"}
                    </p>
                  </div>
                  <div className="overflow-x-auto">
                    <table className="min-w-full text-left text-sm">
                      <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                        <tr>
                          <th className="px-5 py-3">Rank</th>
                          <th className="px-5 py-3">Algorithm</th>
                          <th className="px-5 py-3">Primary Score</th>
                          <th className="px-5 py-3">All Metrics</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {trainResult.model_comparison.map((row, idx) => (
                          <tr key={row.model_name}>
                            <td className="px-5 py-3 font-bold text-indigo-600">
                              #{idx + 1}
                            </td>
                            <td className="px-5 py-3 font-semibold text-slate-800">
                              {row.model_name.replaceAll("_", " ")}
                            </td>
                            <td className="px-5 py-3 font-bold text-emerald-700">
                              {row.primary_score}
                            </td>
                            <td className="px-5 py-3 text-xs text-slate-600">
                              {Object.entries(row.metrics)
                                .filter(([, v]) => typeof v !== "object")
                                .map(([k, v]) => `${k}: ${v}`)
                                .join(" · ")}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {/* Feature Importance */}
              {trainResult.explainability?.feature_importance?.length > 0 && (
                <div className="rounded-2xl border border-slate-200 bg-white p-6">
                  <h3 className="font-bold text-slate-900">
                    Feature Importance (Permutation Explainability)
                  </h3>
                  <p className="mt-1 text-xs text-slate-500">
                    Shows which dataset features most strongly drive predictions.
                  </p>
                  <div className="mt-4 space-y-3">
                    {(() => {
                      const items = trainResult.explainability.feature_importance.slice(0, 8);
                      const maxImp = Math.max(
                        ...items.map((i) => Math.abs(i.importance_mean || 0)),
                        0.0001
                      );
                      return items.map((item) => {
                        const pct = Math.min(
                          100,
                          Math.max(4, (Math.abs(item.importance_mean) / maxImp) * 100)
                        );
                        return (
                          <div key={item.feature}>
                            <div className="mb-1 flex justify-between text-xs">
                              <span className="font-semibold text-slate-700">
                                {item.feature}
                              </span>
                              <span className="text-slate-500">
                                {Number(item.importance_mean).toFixed(4)}
                              </span>
                            </div>
                            <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
                              <div
                                className="h-full rounded-full bg-indigo-600"
                                style={{ width: `${pct}%` }}
                              />
                            </div>
                          </div>
                        );
                      });
                    })()}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* TAB 2: LIVE PREDICTION */}
      {activeTab === "predict" && (
        <div className="rounded-2xl border border-slate-200 bg-white p-6">
          {!trainResult ? (
            <div className="py-10 text-center">
              <Target size={38} className="mx-auto text-slate-300" />
              <h3 className="mt-3 font-bold text-slate-800">
                Train a Model First
              </h3>
              <p className="mt-1 text-sm text-slate-500">
                Train a model in the "Train & Compare Models" tab to unlock live
                real-time predictions for new records.
              </p>
            </div>
          ) : (
            <div className="space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="font-bold text-slate-900">
                    Real-Time Prediction ({trainResult.target_column})
                  </h3>
                  <p className="text-xs text-slate-500">
                    Using trained pipeline: {trainResult.model_name}
                  </p>
                </div>

                <button
                  type="button"
                  onClick={handlePredictSingle}
                  disabled={loading}
                  className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
                >
                  <Sparkles size={16} />
                  Predict Now
                </button>
              </div>

              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {(trainResult.feature_columns || []).map((feat) => (
                  <div key={feat}>
                    <label className="mb-1 block text-xs font-semibold text-slate-600">
                      {feat}
                    </label>
                    <input
                      type="text"
                      value={predictInputs[feat] ?? ""}
                      onChange={(e) =>
                        setPredictInputs((prev) => ({
                          ...prev,
                          [feat]: e.target.value,
                        }))
                      }
                      className="w-full rounded-xl border border-slate-300 px-3 py-2 text-sm outline-none focus:border-indigo-500"
                    />
                  </div>
                ))}
              </div>

              {predictionOutput && (
                <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-5">
                  <p className="text-xs font-semibold uppercase text-emerald-700">
                    Predicted {predictionOutput.target_column}
                  </p>
                  <p className="mt-1 text-3xl font-bold text-slate-900">
                    {typeof predictionOutput.prediction === "number"
                      ? predictionOutput.prediction.toLocaleString(undefined, {
                          maximumFractionDigits: 4,
                        })
                      : String(predictionOutput.prediction)}
                  </p>

                  {predictionOutput.probabilities?.length > 0 && (
                    <div className="mt-4 space-y-2">
                      <p className="text-xs font-semibold text-slate-600">
                        Class Probabilities
                      </p>
                      {predictionOutput.probabilities.slice(0, 5).map((p) => (
                        <div key={p.label} className="flex items-center gap-3 text-xs">
                          <span className="w-28 truncate font-medium text-slate-700">
                            {p.label}
                          </span>
                          <div className="h-2 flex-1 overflow-hidden rounded-full bg-white">
                            <div
                              className="h-full bg-emerald-600"
                              style={{ width: `${p.probability * 100}%` }}
                            />
                          </div>
                          <span className="w-12 text-right font-semibold">
                            {(p.probability * 100).toFixed(1)}%
                          </span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* TAB 3: TIME-SERIES FORECASTING */}
      {activeTab === "forecast" && (
        <div className="space-y-6">
          <div className="rounded-2xl border border-slate-200 bg-white p-6">
            <div className="grid gap-4 md:grid-cols-4 md:items-end">
              <div>
                <label className="mb-2 block text-sm font-semibold text-slate-700">
                  Date Column
                </label>
                <select
                  value={dateColumn}
                  onChange={(e) => setDateColumn(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-500"
                >
                  <option value="">Select date column</option>
                  {(dtColumns.length > 0 ? dtColumns : allColumns).map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="mb-2 block text-sm font-semibold text-slate-700">
                  Metric to Forecast
                </label>
                <select
                  value={metricColumn}
                  onChange={(e) => setMetricColumn(e.target.value)}
                  className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-500"
                >
                  <option value="">Select numeric metric</option>
                  {numColumns.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="mb-2 block text-sm font-semibold text-slate-700">
                  Horizon (Months)
                </label>
                <select
                  value={periods}
                  onChange={(e) => setPeriods(Number(e.target.value))}
                  className="w-full rounded-xl border border-slate-300 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-500"
                >
                  <option value={3}>3 Months</option>
                  <option value={6}>6 Months</option>
                  <option value={12}>12 Months</option>
                </select>
              </div>

              <button
                type="button"
                onClick={handleRunForecast}
                disabled={loading || !datasetId || !dateColumn || !metricColumn}
                className="inline-flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
              >
                {loading ? <Loader2 size={17} className="animate-spin" /> : <TrendingUp size={17} />}
                Generate Forecast
              </button>
            </div>
          </div>

          {forecastResult && (
            <div className="space-y-5">
              <div className="grid gap-4 sm:grid-cols-4">
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <p className="text-xs text-slate-400 uppercase">Trend</p>
                  <p className="mt-1 text-xl font-bold capitalize text-indigo-600">
                    {forecastResult.metrics.trend_direction}
                  </p>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <p className="text-xs text-slate-400 uppercase">Projected Change</p>
                  <p className="mt-1 text-xl font-bold text-slate-900">
                    {forecastResult.metrics.projected_change_percent}%
                  </p>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <p className="text-xs text-slate-400 uppercase">Fit R² Score</p>
                  <p className="mt-1 text-xl font-bold text-slate-900">
                    {forecastResult.metrics.r2_score}
                  </p>
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-4">
                  <p className="text-xs text-slate-400 uppercase">Model MAE</p>
                  <p className="mt-1 text-xl font-bold text-slate-900">
                    {forecastResult.metrics.mae.toLocaleString()}
                  </p>
                </div>
              </div>

              <ForecastLineChart
                historical={forecastResult.historical}
                forecast={forecastResult.forecast}
              />

              <div className="rounded-2xl border border-slate-200 bg-white p-5">
                <h4 className="mb-3 font-bold text-slate-900">
                  Forecasted Values ({forecastResult.metric_column})
                </h4>
                <div className="grid gap-3 sm:grid-cols-3 md:grid-cols-6">
                  {forecastResult.forecast.map((f) => (
                    <div key={f.period} className="rounded-xl bg-emerald-50 p-3">
                      <p className="text-xs text-emerald-700">{f.period.slice(0, 7)}</p>
                      <p className="mt-1 font-bold text-slate-900">
                        {f.predicted.toLocaleString()}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 4: SEGMENTATION & ANOMALY DETECTION */}
      {activeTab === "segments" && (
        <div className="grid gap-6 lg:grid-cols-2">
          {/* Segmentation */}
          <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="font-bold text-slate-900">
                  K-Means Data Segmentation
                </h3>
                <p className="text-xs text-slate-500">
                  Group similar records/customers automatically.
                </p>
              </div>
              <Layers size={20} className="text-indigo-600" />
            </div>

            <div className="flex items-end gap-3">
              <div className="flex-1">
                <label className="mb-1 block text-xs font-semibold text-slate-600">
                  Number of Segments
                </label>
                <select
                  value={nClusters}
                  onChange={(e) => setNClusters(Number(e.target.value))}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm"
                >
                  {[2, 3, 4, 5, 6].map((n) => (
                    <option key={n} value={n}>
                      {n} Segments
                    </option>
                  ))}
                </select>
              </div>

              <button
                type="button"
                onClick={handleRunSegmentation}
                disabled={loading || !datasetId}
                className="rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
              >
                Run Clustering
              </button>
            </div>

            {segmentResult && (
              <div className="space-y-3 pt-2">
                {segmentResult.silhouette_score !== null && (
                  <p className="text-xs text-slate-500">
                    Silhouette Score:{" "}
                    <strong className="text-indigo-600">
                      {segmentResult.silhouette_score}
                    </strong>
                  </p>
                )}
                {segmentResult.segments.map((seg) => (
                  <div
                    key={seg.cluster_id}
                    className="rounded-xl border border-slate-100 bg-slate-50 p-4"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-slate-800">{seg.label}</span>
                      <span className="rounded-full bg-indigo-100 px-2.5 py-0.5 text-xs font-semibold text-indigo-700">
                        {seg.record_count} rows ({seg.share_percent}%)
                      </span>
                    </div>
                    <div className="mt-2 flex flex-wrap gap-2 text-xs text-slate-600">
                      {Object.entries(seg.feature_averages)
                        .slice(0, 4)
                        .map(([k, v]) => (
                          <span key={k} className="rounded bg-white px-2 py-1">
                            {k}: <strong>{v.toLocaleString()}</strong>
                          </span>
                        ))}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Anomaly Detection */}
          <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="font-bold text-slate-900">
                  Anomaly & Risk Detection
                </h3>
                <p className="text-xs text-slate-500">
                  Isolation Forest outlier scoring across numeric features.
                </p>
              </div>
              <ShieldAlert size={20} className="text-amber-600" />
            </div>

            <div className="flex items-end gap-3">
              <div className="flex-1">
                <label className="mb-1 block text-xs font-semibold text-slate-600">
                  Sensitivity (Contamination)
                </label>
                <select
                  value={contamination}
                  onChange={(e) => setContamination(Number(e.target.value))}
                  className="w-full rounded-xl border border-slate-300 px-3 py-2.5 text-sm"
                >
                  <option value={0.02}>2% (Strict)</option>
                  <option value={0.05}>5% (Standard)</option>
                  <option value={0.1}>10% (Broad)</option>
                </select>
              </div>

              <button
                type="button"
                onClick={handleRunAnomalies}
                disabled={loading || !datasetId}
                className="rounded-xl bg-amber-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-amber-700 disabled:opacity-50"
              >
                Detect Anomalies
              </button>
            </div>

            {anomalyResult && (
              <div className="space-y-3 pt-2">
                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-xl bg-amber-50 p-3">
                    <p className="text-xs text-amber-700">Anomalies Flagged</p>
                    <p className="text-xl font-bold text-amber-900">
                      {anomalyResult.anomalies_detected ?? anomalyResult.anomaly_count ?? 0}
                    </p>
                  </div>
                  <div className="rounded-xl bg-slate-50 p-3">
                    <p className="text-xs text-slate-500">Anomaly Rate</p>
                    <p className="text-xl font-bold text-slate-900">
                      {anomalyResult.anomaly_percentage ?? 0}%
                    </p>
                  </div>
                </div>

                {(anomalyResult.top_anomalies || []).length > 0 && (
                  <div className="max-h-64 overflow-auto rounded-xl border border-slate-200">
                    <table className="min-w-full text-left text-xs">
                      <thead className="bg-slate-50 text-slate-500">
                        <tr>
                          <th className="px-3 py-2">Row</th>
                          <th className="px-3 py-2">Score</th>
                          <th className="px-3 py-2">Snapshot</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {anomalyResult.top_anomalies.slice(0, 8).map((row, idx) => (
                          <tr key={idx}>
                            <td className="px-3 py-2 font-semibold">
                              #{row.row_index ?? idx}
                            </td>
                            <td className="px-3 py-2 text-amber-700 font-semibold">
                              {Number(row.anomaly_score || 0).toFixed(3)}
                            </td>
                            <td className="px-3 py-2 text-slate-600">
                              {Object.entries(row)
                                .filter(([k]) => k !== "row_index" && k !== "anomaly_score")
                                .slice(0, 3)
                                .map(([k, v]) => `${k}: ${v}`)
                                .join(" · ")}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default MLPredictions;