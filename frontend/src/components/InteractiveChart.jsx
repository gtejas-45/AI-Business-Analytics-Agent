import { useEffect, useState } from "react";
import { BarChart3, Loader2, RefreshCw } from "lucide-react";
import { getChartData, getDatasetColumns } from "../services/api";

function InteractiveSvgChart({ data }) {
  const [hovered, setHovered] = useState(null);

  if (!data) return null;

  const width = 760;
  const height = 300;
  const pad = { top: 24, right: 24, bottom: 64, left: 70 };
  const plotW = width - pad.left - pad.right;
  const plotH = height - pad.top - pad.bottom;

  if (data.chart_type === "scatter") {
    const pts = data.points || [];
    if (pts.length === 0) {
      return (
        <p className="py-10 text-center text-sm text-slate-500 dark:text-slate-400">
          No numeric points available for scatter plot.
        </p>
      );
    }

    const xs = pts.map((p) => p.x);
    const ys = pts.map((p) => p.y);
    const minX = Math.min(...xs);
    const maxX = Math.max(...xs);
    const minY = Math.min(...ys);
    const maxY = Math.max(...ys);
    const rx = maxX - minX || 1;
    const ry = maxY - minY || 1;

    return (
      <div className="relative overflow-x-auto rounded-xl border border-slate-100 bg-slate-50/50 p-3 dark:border-slate-800 dark:bg-slate-950/50">
        <svg viewBox={`0 0 ${width} ${height}`} className="w-full min-w-[540px]">
          {[0, 0.5, 1].map((t) => {
            const y = pad.top + plotH * (1 - t);
            const val = minY + ry * t;
            return (
              <g key={t}>
                <line
                  x1={pad.left}
                  y1={y}
                  x2={width - pad.right}
                  y2={y}
                  stroke="currentColor"
                  className="text-slate-200 dark:text-slate-700"
                />
                <text
                  x={pad.left - 8}
                  y={y + 4}
                  textAnchor="end"
                  fontSize="10"
                  fill="currentColor"
                  className="text-slate-500 dark:text-slate-400"
                >
                  {val.toLocaleString(undefined, { maximumFractionDigits: 1 })}
                </text>
              </g>
            );
          })}
          {pts.map((p, idx) => {
            const cx = pad.left + ((p.x - minX) / rx) * plotW;
            const cy = pad.top + plotH - ((p.y - minY) / ry) * plotH;
            return (
              <circle
                key={idx}
                cx={cx}
                cy={cy}
                r={hovered?.idx === idx ? 6 : 4}
                fill="#6366F1"
                fillOpacity="0.8"
                onMouseEnter={() =>
                  setHovered({
                    idx,
                    title: `${data.x_column}: ${p.x.toLocaleString()}`,
                    subtitle: `${data.y_column}: ${p.y.toLocaleString()}`,
                  })
                }
                onMouseLeave={() => setHovered(null)}
              />
            );
          })}
        </svg>
        {hovered && (
          <div className="mt-2 inline-block rounded-lg bg-slate-900 px-3 py-1.5 text-xs text-white dark:bg-indigo-600">
            {hovered.title} · {hovered.subtitle}
          </div>
        )}
      </div>
    );
  }

  const pts = data.points || [];
  if (pts.length === 0) {
    return (
      <p className="py-10 text-center text-sm text-slate-500 dark:text-slate-400">
        No data points available for this selection.
      </p>
    );
  }

  const vals = pts.map((p) => Number(p.value || 0));
  const maxVal = Math.max(...vals, 0);
  const minVal = Math.min(...vals, 0);
  const range = maxVal - minVal || 1;

  if (data.chart_type === "line") {
    const coords = pts.map((p, idx) => {
      const x =
        pts.length === 1
          ? pad.left + plotW / 2
          : pad.left + (idx / (pts.length - 1)) * plotW;
      const y = pad.top + plotH - ((p.value - minVal) / range) * plotH;
      return { ...p, x, y };
    });
    const pathD = coords
      .map((c, idx) => `${idx === 0 ? "M" : "L"}${c.x},${c.y}`)
      .join(" ");

    return (
      <div className="overflow-x-auto rounded-xl border border-slate-100 bg-slate-50/50 p-3 dark:border-slate-800 dark:bg-slate-950/50">
        <svg viewBox={`0 0 ${width} ${height}`} className="w-full min-w-[540px]">
          {[0, 0.5, 1].map((t) => {
            const y = pad.top + plotH * (1 - t);
            const val = minVal + range * t;
            return (
              <g key={t}>
                <line
                  x1={pad.left}
                  y1={y}
                  x2={width - pad.right}
                  y2={y}
                  stroke="currentColor"
                  className="text-slate-200 dark:text-slate-700"
                />
                <text
                  x={pad.left - 8}
                  y={y + 4}
                  textAnchor="end"
                  fontSize="10"
                  fill="currentColor"
                  className="text-slate-500 dark:text-slate-400"
                >
                  {val.toLocaleString(undefined, { maximumFractionDigits: 1 })}
                </text>
              </g>
            );
          })}
          <path d={pathD} fill="none" stroke="#6366F1" strokeWidth="2.5" />
          {coords.map((c, idx) => (
            <g key={idx}>
              <circle
                cx={c.x}
                cy={c.y}
                r={hovered?.idx === idx ? 6 : 4}
                fill="#6366F1"
                onMouseEnter={() =>
                  setHovered({ idx, title: c.label, subtitle: c.value.toLocaleString() })
                }
                onMouseLeave={() => setHovered(null)}
              />
              {(idx === 0 || idx === coords.length - 1 || idx % Math.ceil(coords.length / 6) === 0) && (
                <text
                  x={c.x}
                  y={height - 20}
                  textAnchor="middle"
                  fontSize="10"
                  fill="currentColor"
                  className="text-slate-500 dark:text-slate-400"
                >
                  {String(c.label).slice(0, 10)}
                </text>
              )}
            </g>
          ))}
        </svg>
        {hovered && (
          <div className="mt-2 inline-block rounded-lg bg-slate-900 px-3 py-1.5 text-xs text-white dark:bg-indigo-600">
            <strong>{hovered.title}:</strong> {hovered.subtitle}
          </div>
        )}
      </div>
    );
  }

  // Bar / Distribution chart
  const barGap = 8;
  const barW = Math.max(12, Math.floor((plotW - barGap * pts.length) / pts.length));

  return (
    <div className="overflow-x-auto rounded-xl border border-slate-100 bg-slate-50/50 p-3 dark:border-slate-800 dark:bg-slate-950/50">
      <svg viewBox={`0 0 ${width} ${height}`} className="w-full min-w-[540px]">
        {[0, 0.5, 1].map((t) => {
          const y = pad.top + plotH * (1 - t);
          const val = minVal + range * t;
          return (
            <g key={t}>
              <line
                x1={pad.left}
                y1={y}
                x2={width - pad.right}
                y2={y}
                stroke="currentColor"
                className="text-slate-200 dark:text-slate-700"
              />
              <text
                x={pad.left - 8}
                y={y + 4}
                textAnchor="end"
                fontSize="10"
                fill="currentColor"
                className="text-slate-500 dark:text-slate-400"
              >
                {val.toLocaleString(undefined, { maximumFractionDigits: 1 })}
              </text>
            </g>
          );
        })}

        {pts.map((p, idx) => {
          const barH = Math.max(2, ((p.value - minVal) / range) * plotH);
          const x = pad.left + idx * (barW + barGap);
          const y = pad.top + plotH - barH;
          const active = hovered?.idx === idx;
          return (
            <g key={idx}>
              <rect
                x={x}
                y={y}
                width={barW}
                height={barH}
                rx="4"
                fill={active ? "#4F46E5" : "#6366F1"}
                onMouseEnter={() =>
                  setHovered({ idx, title: p.label, subtitle: p.value.toLocaleString() })
                }
                onMouseLeave={() => setHovered(null)}
              />
              <text
                x={x + barW / 2}
                y={height - 42}
                textAnchor="end"
                fontSize="9"
                fill="currentColor"
                className="text-slate-600 dark:text-slate-300"
                transform={`rotate(-30 ${x + barW / 2} ${height - 42})`}
              >
                {String(p.label).slice(0, 12)}
              </text>
            </g>
          );
        })}
      </svg>
      {hovered && (
        <div className="mt-2 inline-block rounded-lg bg-slate-900 px-3 py-1.5 text-xs text-white dark:bg-indigo-600">
          <strong>{hovered.title}:</strong> {hovered.subtitle}
        </div>
      )}
    </div>
  );
}

function InteractiveChart({ datasetId }) {
  const [columnsState, setColumnsState] = useState({ id: "", data: null });
  const [chartType, setChartType] = useState("bar");
  const [xColumn, setXColumn] = useState("");
  const [yColumn, setYColumn] = useState("");
  const [aggregation, setAggregation] = useState("sum");
  const [chartData, setChartData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    let active = true;
    if (!datasetId) return;

    getDatasetColumns(datasetId)
      .then((info) => {
        if (!active) return;
        setColumnsState({ id: datasetId, data: info });
        const cat = info.detected_columns?.categorical || [];
        const num = info.detected_columns?.numerical || [];
        const all = info.columns || [];
        setXColumn(cat[0] || all[0] || "");
        setYColumn(num[0] || "");
      })
      .catch(() => {
        if (active) setColumnsState({ id: datasetId, data: null });
      });

    return () => {
      active = false;
    };
  }, [datasetId]);

  const columnsInfo = columnsState.id === datasetId ? columnsState.data : null;

  useEffect(() => {
    let active = true;
    if (!datasetId || !xColumn) return;

    async function fetchChart() {
      try {
        setLoading(true);
        setError("");
        const data = await getChartData(datasetId, {
          chart_type: chartType,
          x_column: xColumn,
          y_column: yColumn || null,
          aggregation,
          limit: 12,
        });
        if (active) setChartData(data);
      } catch (err) {
        if (active) {
          setError(err.response?.data?.detail || "Could not load interactive chart.");
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    fetchChart();
    return () => {
      active = false;
    };
  }, [datasetId, chartType, xColumn, yColumn, aggregation, refreshKey]);

  function loadChart() {
    setRefreshKey((k) => k + 1);
  }

  if (!datasetId) return null;

  const allCols = columnsInfo?.columns || [];
  const numCols = columnsInfo?.detected_columns?.numerical || [];

  return (
    <section className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <BarChart3 size={20} className="text-indigo-600 dark:text-indigo-400" />
          <div>
            <h3 className="font-bold text-slate-900 dark:text-white">
              Interactive Chart Explorer
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Hover over bars or points to inspect exact business values.
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={loadChart}
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
        >
          <RefreshCw size={14} className={loading ? "animate-spin" : ""} />
          Refresh Chart
        </button>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <label className="mb-1 block text-xs font-semibold text-slate-500 dark:text-slate-400">
            Chart Type
          </label>
          <select
            value={chartType}
            onChange={(e) => setChartType(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
          >
            <option value="bar">Bar Chart</option>
            <option value="line">Line / Trend Chart</option>
            <option value="scatter">Scatter Plot</option>
            <option value="distribution">Distribution</option>
          </select>
        </div>

        <div>
          <label className="mb-1 block text-xs font-semibold text-slate-500 dark:text-slate-400">
            X-Axis Column
          </label>
          <select
            value={xColumn}
            onChange={(e) => setXColumn(e.target.value)}
            className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 dark:border-slate-700 dark:bg-slate-800 dark:text-white"
          >
            {allCols.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="mb-1 block text-xs font-semibold text-slate-500 dark:text-slate-400">
            Y-Axis Metric
          </label>
          <select
            value={yColumn}
            onChange={(e) => setYColumn(e.target.value)}
            disabled={chartType === "distribution"}
            className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 disabled:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-white dark:disabled:bg-slate-800/50"
          >
            <option value="">Count (Frequency)</option>
            {numCols.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="mb-1 block text-xs font-semibold text-slate-500 dark:text-slate-400">
            Aggregation
          </label>
          <select
            value={aggregation}
            onChange={(e) => setAggregation(e.target.value)}
            disabled={chartType === "scatter" || chartType === "distribution" || !yColumn}
            className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 disabled:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-white dark:disabled:bg-slate-800/50"
          >
            <option value="sum">Sum</option>
            <option value="mean">Average</option>
            <option value="count">Count</option>
          </select>
        </div>
      </div>

      {error && (
        <p className="rounded-xl bg-red-50 p-3 text-xs text-red-700 dark:bg-red-950/40 dark:text-red-300">
          {error}
        </p>
      )}

      {loading ? (
        <div className="flex items-center justify-center py-12 text-indigo-600 dark:text-indigo-400">
          <Loader2 size={28} className="animate-spin" />
        </div>
      ) : (
        <InteractiveSvgChart data={chartData} />
      )}
    </section>
  );
}

export default InteractiveChart;
