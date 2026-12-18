/**
 * Centralized API Client for InsightForge AI.
 *
 * - Automatically attaches Bearer JWT tokens from localStorage.
 * - Handles 401 session expiration cleanly by notifying the app.
 * - Appends auth tokens to direct file download / chart image URLs.
 */

import axios from "axios";

export const TOKEN_STORAGE_KEY = "insightforge_auth_token";
export const USER_STORAGE_KEY = "insightforge_auth_user";

const api = axios.create({
  baseURL:
    import.meta.env.VITE_API_BASE_URL ||
    "http://127.0.0.1:8000",
  timeout: 180000,
});

export function getStoredToken() {
  return localStorage.getItem(TOKEN_STORAGE_KEY) || "";
}

export function setAuthSession(token, user) {
  if (token) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  }
  if (user) {
    localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user));
  }
}

export function clearAuthSession() {
  localStorage.removeItem(TOKEN_STORAGE_KEY);
  localStorage.removeItem(USER_STORAGE_KEY);
}

// Attach JWT Bearer token to every outgoing API request
api.interceptors.request.use((config) => {
  const token = getStoredToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Broadcast auth expiration if backend rejects a stored token with 401
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status;
    const url = error.config?.url || "";
    if (status === 401 && !url.includes("/api/auth/login") && !url.includes("/api/auth/register")) {
      clearAuthSession();
      window.dispatchEvent(new CustomEvent("insightforge:unauthorized"));
    }
    return Promise.reject(error);
  }
);

// =====================================================
// AUTHENTICATION & SETTINGS
// =====================================================

export async function registerUser(payload) {
  const response = await api.post("/api/auth/register", payload);
  return response.data;
}

export async function loginUser(payload) {
  const response = await api.post("/api/auth/login", payload);
  return response.data;
}

export async function getMe() {
  const response = await api.get("/api/auth/me");
  return response.data;
}

export async function updateMe(payload) {
  const response = await api.put("/api/auth/me", payload);
  return response.data;
}

export async function changePassword(payload) {
  const response = await api.post("/api/auth/change-password", payload);
  return response.data;
}

// =====================================================
// ADMIN PORTAL (PRIVACY-PRESERVING TELEMETRY)
// =====================================================

export async function getAdminOverview() {
  const response = await api.get("/api/admin/overview");
  return response.data;
}

export async function getAdminUsers() {
  const response = await api.get("/api/admin/users");
  return response.data.users;
}

export async function getAdminActivityLogs({ action = "", llmMode = "", limit = 100 } = {}) {
  const params = new URLSearchParams();
  if (action) params.set("action", action);
  if (llmMode) params.set("llm_mode", llmMode);
  params.set("limit", String(limit));
  const response = await api.get(`/api/admin/activity-logs?${params.toString()}`);
  return response.data.logs;
}

// =====================================================
// DATASETS, PREVIEW, PROFILE, CLEANING & DELETE
// =====================================================

export async function getDatasets() {
  const response = await api.get("/api/datasets");
  return response.data.datasets;
}

export async function uploadDataset(file) {
  const formData = new FormData();
  formData.append("file", file);
  const response = await api.post("/api/upload", formData);
  return response.data;
}

export async function previewDataset(datasetId, version = "active", limit = 25) {
  const response = await api.get(
    `/api/datasets/${datasetId}/preview?version=${version}&limit=${limit}`
  );
  return response.data;
}

export async function deleteDataset(datasetId) {
  const response = await api.delete(`/api/datasets/${datasetId}`);
  return response.data;
}

export async function getDatasetProfile(datasetId) {
  const response = await api.get(`/api/datasets/${datasetId}/profile`);
  return response.data;
}

export async function cleanDataset(
  datasetId,
  { useAi = false, handleOutliers = true, outlierStrategy = "cap" } = {}
) {
  const response = await api.post(`/api/datasets/${datasetId}/clean`, {
    use_ai: useAi,
    handle_outliers: handleOutliers,
    outlier_strategy: outlierStrategy,
  });
  return response.data;
}

// =====================================================
// EDA & CHARTS
// =====================================================

export async function getEda(datasetId) {
  const response = await api.get(`/api/datasets/${datasetId}/eda`);
  return response.data;
}

export function getEdaChartUrl(datasetId, chartPath) {
  const filename = String(chartPath).split(/[\\/]/).pop();
  const token = getStoredToken();
  const query = token ? `?token=${encodeURIComponent(token)}` : "";
  return (
    `${api.defaults.baseURL}/api/datasets/` +
    `${datasetId}/eda/charts/${encodeURIComponent(filename)}${query}`
  );
}

// =====================================================
// KPIs & AI ANALYST
// =====================================================

export async function getKpis(datasetId, semanticMapping = {}, useAi = false) {
  const response = await api.post(`/api/datasets/${datasetId}/kpis`, {
    semantic_mapping: semanticMapping,
    use_ai: useAi,
  });
  return response.data;
}

export async function runAIAnalysis(datasetId, analysisData) {
  const response = await api.post(
    `/api/datasets/${datasetId}/analyze`,
    {
      question: analysisData.question,
      enable_llm_agents: analysisData.enable_llm_agents ?? false,
      semantic_mapping: analysisData.semantic_mapping || {},
      target_column: analysisData.target_column || null,
      task_type: analysisData.task_type || null,
      feature_columns: analysisData.feature_columns || null,
      confirm_task: analysisData.confirm_task ?? false,
      metric_column: analysisData.metric_column || null,
      group_columns: analysisData.group_columns || null,
      date_column: analysisData.date_column || null,
      conversation_history: analysisData.conversation_history || [],
    },
    { timeout: 180000 }
  );
  return response.data;
}

// =====================================================
// HEALTH, DASHBOARD, HISTORY & INTERACTIVE CHARTS
// =====================================================

export async function getHealth() {
  const response = await api.get("/api/health");
  return response.data;
}

export async function getDashboardStats() {
  const response = await api.get("/api/dashboard/stats");
  return response.data;
}

export async function getAllHistory({
  datasetId = "",
  analysisType = "",
  limit = 50,
} = {}) {
  const params = new URLSearchParams();
  if (datasetId) params.set("dataset_id", datasetId);
  if (analysisType) params.set("analysis_type", analysisType);
  params.set("limit", String(limit));

  const response = await api.get(`/api/history?${params.toString()}`);
  return response.data.history;
}

export async function deleteHistoryItem(historyId) {
  const response = await api.delete(`/api/history/${historyId}`);
  return response.data;
}

export async function clearAllHistory(datasetId = "") {
  const query = datasetId ? `?dataset_id=${encodeURIComponent(datasetId)}` : "";
  const response = await api.delete(`/api/history${query}`);
  return response.data;
}

export async function getDatasetColumns(datasetId) {
  const response = await api.get(`/api/datasets/${datasetId}/columns`);
  return response.data;
}

export async function getChartData(datasetId, payload) {
  const response = await api.post(`/api/datasets/${datasetId}/chart-data`, payload);
  return response.data;
}

// =====================================================
// ML STUDIO
// =====================================================

export async function suggestMlTask(datasetId, targetColumn) {
  const response = await api.post(`/api/datasets/${datasetId}/ml/suggest-task`, {
    target_column: targetColumn,
  });
  return response.data;
}

export async function getMlCorrelations(datasetId, targetColumn, taskType = null) {
  const response = await api.post(`/api/datasets/${datasetId}/ml/correlations`, {
    target_column: targetColumn,
    task_type: taskType,
  });
  return response.data;
}

export async function trainMlModel(datasetId, payload) {
  const response = await api.post(`/api/datasets/${datasetId}/ml/train`, payload, {
    timeout: 180000,
  });
  return response.data;
}

export async function predictMlRecord(datasetId, payload) {
  const response = await api.post(`/api/datasets/${datasetId}/ml/predict`, payload);
  return response.data;
}

export async function forecastMlMetric(datasetId, payload) {
  const response = await api.post(`/api/datasets/${datasetId}/ml/forecast`, payload);
  return response.data;
}

export async function segmentMlData(datasetId, payload) {
  const response = await api.post(`/api/datasets/${datasetId}/ml/segment`, payload);
  return response.data;
}

export async function detectMlAnomalies(datasetId, payload) {
  const response = await api.post(`/api/datasets/${datasetId}/ml/anomalies`, payload);
  return response.data;
}

export function getExportUrl(datasetId, format = "pdf") {
  const token = getStoredToken();
  const query = token ? `?token=${encodeURIComponent(token)}` : "";
  return `${api.defaults.baseURL}/api/datasets/${datasetId}/export/${format}${query}`;
}

export default api;
