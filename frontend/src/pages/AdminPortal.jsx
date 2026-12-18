import { useEffect, useState } from "react";
import {
  Activity,
  Bot,
  Database,
  Loader2,
  RefreshCw,
  ShieldCheck,
  Users,
  AlertCircle,
} from "lucide-react";

import {
  getAdminActivityLogs,
  getAdminOverview,
  getAdminUsers,
} from "../services/api";

function AdminPortal() {
  const [overview, setOverview] = useState(null);
  const [users, setUsers] = useState([]);
  const [logs, setLogs] = useState([]);
  const [actionFilter, setActionFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    let active = true;
    async function fetchAdminData() {
      try {
        setLoading(true);
        setError("");
        const [ov, us, lg] = await Promise.all([
          getAdminOverview(),
          getAdminUsers(),
          getAdminActivityLogs({ action: actionFilter, limit: 100 }),
        ]);
        if (!active) return;
        setOverview(ov);
        setUsers(us || []);
        setLogs(lg || []);
      } catch (err) {
        if (active) {
          setError(err.response?.data?.detail || "Unable to load admin telemetry.");
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    fetchAdminData();
    return () => {
      active = false;
    };
  }, [actionFilter, refreshKey]);

  const m = overview?.metrics || {};

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <div className="rounded-xl bg-indigo-100 p-2 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
              <ShieldCheck size={22} />
            </div>
            <h2 className="text-2xl font-bold text-slate-900 dark:text-white">
              Admin Monitoring Portal
            </h2>
          </div>
          <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
            Monitor registered users, stated purposes, AI agents used, and analysis telemetry.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setRefreshKey((k) => k + 1)}
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
        >
          <RefreshCw size={16} className={loading ? "animate-spin" : ""} />
          Refresh Logs
        </button>
      </div>

      {/* Privacy Notice Banner */}
      <div className="flex items-center gap-3 rounded-2xl border border-emerald-200 bg-emerald-50/80 p-4 text-xs font-medium text-emerald-900 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-200">
        <ShieldCheck size={18} className="shrink-0 text-emerald-600 dark:text-emerald-400" />
        <span>
          <strong>Privacy-Preserving Audit Mode:</strong> This portal logs user actions, purpose,
          agents invoked, analysis types, and execution modes — private user dataset rows and chat
          questions/answers are never stored or exposed here.
        </span>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300">
          <AlertCircle size={18} />
          <span>{error}</span>
        </div>
      )}

      {loading && !overview ? (
        <div className="flex items-center justify-center rounded-2xl border border-slate-200 bg-white p-14 dark:border-slate-800 dark:bg-slate-900">
          <Loader2 size={28} className="animate-spin text-indigo-600" />
        </div>
      ) : (
        <>
          {/* Aggregate Metric Cards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <Users size={20} className="text-indigo-600" />
              <p className="mt-2 text-xs text-slate-500">Registered Users</p>
              <h3 className="mt-1 text-2xl font-bold">{m.total_users ?? 0}</h3>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <Database size={20} className="text-blue-600" />
              <p className="mt-2 text-xs text-slate-500">Stored Datasets</p>
              <h3 className="mt-1 text-2xl font-bold">{m.total_datasets ?? 0}</h3>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <Bot size={20} className="text-emerald-600" />
              <p className="mt-2 text-xs text-slate-500">Completed Analyses</p>
              <h3 className="mt-1 text-2xl font-bold">{m.total_analyses ?? 0}</h3>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <Activity size={20} className="text-violet-600" />
              <p className="mt-2 text-xs text-slate-500">Audit Events Logged</p>
              <h3 className="mt-1 text-2xl font-bold">{m.total_logged_events ?? 0}</h3>
            </div>
          </div>

          {/* Agents Used, Analysis Breakdown & Purpose Distribution */}
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <h3 className="font-bold text-slate-900 dark:text-white">Agents Used</h3>
              <div className="mt-4 space-y-2.5">
                {(overview?.agent_usage || []).length === 0 ? (
                  <p className="text-xs text-slate-400">No agent runs recorded yet.</p>
                ) : (
                  overview.agent_usage.map((item) => (
                    <div key={item.agent} className="flex items-center justify-between text-xs">
                      <span className="font-medium text-slate-700 dark:text-slate-300">
                        {item.agent.replaceAll("_", " ")}
                      </span>
                      <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 font-bold text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
                        {item.count}
                      </span>
                    </div>
                  ))
                )}
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <h3 className="font-bold text-slate-900 dark:text-white">Analysis Types</h3>
              <div className="mt-4 space-y-2.5">
                {(overview?.analysis_breakdown || []).length === 0 ? (
                  <p className="text-xs text-slate-400">No analyses logged yet.</p>
                ) : (
                  overview.analysis_breakdown.map((item) => (
                    <div key={item.analysis_type} className="flex items-center justify-between text-xs">
                      <span className="font-medium text-slate-700 dark:text-slate-300">
                        {item.analysis_type.replaceAll("_", " ")}
                      </span>
                      <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 font-bold text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300">
                        {item.count}
                      </span>
                    </div>
                  ))
                )}
              </div>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <h3 className="font-bold text-slate-900 dark:text-white">User Purposes & LLM Modes</h3>
              <div className="mt-4 space-y-2.5">
                {(overview?.purpose_breakdown || []).map((item) => (
                  <div key={item.purpose} className="flex items-center justify-between gap-2 text-xs">
                    <span className="truncate font-medium text-slate-700 dark:text-slate-300">
                      {item.purpose}
                    </span>
                    <span className="shrink-0 rounded-full bg-violet-50 px-2.5 py-0.5 font-bold text-violet-700 dark:bg-violet-950 dark:text-violet-300">
                      {item.users} user(s)
                    </span>
                  </div>
                ))}
              </div>
              {Object.keys(overview?.llm_mode_breakdown || {}).length > 0 && (
                <div className="mt-4 border-t border-slate-100 pt-3 dark:border-slate-800">
                  <p className="mb-2 text-[11px] font-semibold uppercase text-slate-400">Execution Modes</p>
                  <div className="flex flex-wrap gap-2">
                    {Object.entries(overview.llm_mode_breakdown).map(([mode, cnt]) => (
                      <span key={mode} className="rounded-lg bg-slate-100 px-2.5 py-1 text-xs font-medium dark:bg-slate-800">
                        {mode}: {cnt}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Registered Users Table */}
          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
            <div className="border-b border-slate-200 p-5 dark:border-slate-800">
              <h3 className="font-bold text-slate-900 dark:text-white">
                Registered Users & Purpose Overview
              </h3>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full text-left text-xs">
                <thead className="bg-slate-50 uppercase text-slate-500 dark:bg-slate-800">
                  <tr>
                    <th className="px-4 py-3">User</th>
                    <th className="px-4 py-3">Masked Email</th>
                    <th className="px-4 py-3">Role</th>
                    <th className="px-4 py-3">Purpose</th>
                    <th className="px-4 py-3">Datasets</th>
                    <th className="px-4 py-3">Analyses</th>
                    <th className="px-4 py-3">Last Active</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {users.map((u) => (
                    <tr key={u.id}>
                      <td className="px-4 py-3 font-semibold text-slate-900 dark:text-white">{u.full_name}</td>
                      <td className="px-4 py-3 font-mono text-slate-500">{u.email_masked}</td>
                      <td className="px-4 py-3">
                        <span className={`rounded-full px-2 py-0.5 font-semibold ${u.role === "admin" ? "bg-indigo-100 text-indigo-700" : "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300"}`}>
                          {u.role}
                        </span>
                      </td>
                      <td className="px-4 py-3">{u.purpose}</td>
                      <td className="px-4 py-3 font-semibold">{u.datasets_count}</td>
                      <td className="px-4 py-3 font-semibold">{u.analyses_count}</td>
                      <td className="px-4 py-3 text-slate-500">
                        {u.last_login_at ? new Date(u.last_login_at).toLocaleString() : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Privacy-Safe Activity Audit Log */}
          <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 p-5 dark:border-slate-800">
              <div>
                <h3 className="font-bold text-slate-900 dark:text-white">
                  Privacy-Safe Activity Audit Log
                </h3>
                <p className="text-xs text-slate-500">
                  Action, agent usage, and mode history without exposing private dataset contents
                </p>
              </div>
              <select
                value={actionFilter}
                onChange={(e) => setActionFilter(e.target.value)}
                className="rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs dark:border-slate-700 dark:bg-slate-800"
              >
                <option value="">All Actions</option>
                <option value="dataset_upload">Dataset Upload</option>
                <option value="data_cleaning">Data Cleaning</option>
                <option value="ai_analysis">AI Analysis</option>
                <option value="kpi_calculation">KPI Calculation</option>
                <option value="ml_train">ML Training</option>
                <option value="eda_run">EDA Run</option>
                <option value="report_export">Report Export</option>
              </select>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full text-left text-xs">
                <thead className="bg-slate-50 uppercase text-slate-500 dark:bg-slate-800">
                  <tr>
                    <th className="px-4 py-3">Time</th>
                    <th className="px-4 py-3">User</th>
                    <th className="px-4 py-3">Purpose</th>
                    <th className="px-4 py-3">Action</th>
                    <th className="px-4 py-3">Agents Used</th>
                    <th className="px-4 py-3">Mode</th>
                    <th className="px-4 py-3">Duration</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {logs.map((log) => (
                    <tr key={log.id}>
                      <td className="whitespace-nowrap px-4 py-2.5 text-slate-500">
                        {log.created_at ? new Date(log.created_at).toLocaleString() : "—"}
                      </td>
                      <td className="px-4 py-2.5 font-semibold">
                        {log.user_name} <span className="font-mono text-[10px] text-slate-400">({log.user_email_masked})</span>
                      </td>
                      <td className="px-4 py-2.5 text-slate-600 dark:text-slate-300">{log.user_purpose}</td>
                      <td className="px-4 py-2.5 font-medium text-indigo-600 dark:text-indigo-400">{log.action}</td>
                      <td className="px-4 py-2.5">
                        {(log.agents_used || []).length > 0 ? log.agents_used.join(", ") : "—"}
                      </td>
                      <td className="px-4 py-2.5">{log.llm_mode || "—"}</td>
                      <td className="px-4 py-2.5">
                        {log.execution_time_seconds !== null && log.execution_time_seconds !== undefined
                          ? `${log.execution_time_seconds}s`
                          : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}

export default AdminPortal;
