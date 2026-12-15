
import axios from "axios";

const api = axios.create({
  baseURL:
    import.meta.env.VITE_API_BASE_URL ||
    "http://127.0.0.1:8000",

  timeout: 180000,
});


// =====================================================
// 1. FETCH ALL DATASETS
// =====================================================

export async function getDatasets() {

  const response = await api.get(
    "/api/datasets"
  );

  return response.data.datasets;
}


// =====================================================
// 2. UPLOAD DATASET
// =====================================================

export async function uploadDataset(file) {

  const formData = new FormData();

  formData.append("file", file);

  const response = await api.post(
    "/api/upload",
    formData
  );

  return response.data;
}


// =====================================================
// 3. FETCH DATASET PROFILE
// =====================================================

export async function getDatasetProfile(datasetId) {

  const response = await api.get(
    `/api/datasets/${datasetId}/profile`
  );

  return response.data;
}


// =====================================================
// 4. CLEAN DATASET
// =====================================================

export async function cleanDataset(datasetId) {

  const response = await api.post(
    `/api/datasets/${datasetId}/clean`
  );

  return response.data;
}


// =====================================================
// 5. GENERATE EDA
// =====================================================

export async function getEda(datasetId) {

  const response = await api.get(
    `/api/datasets/${datasetId}/eda`
  );

  return response.data;
}


// =====================================================
// 6. BUILD EDA CHART URL
// =====================================================

export function getEdaChartUrl(datasetId, chartPath) {

  const filename = String(chartPath)
    .split(/[\\/]/)
    .pop();

  return (
    `${api.defaults.baseURL}/api/datasets/` +
    `${datasetId}/eda/charts/${encodeURIComponent(filename)}`
  );
}


// =====================================================
// 7. CALCULATE KPIs
// =====================================================

export async function getKpis(
  datasetId,
  semanticMapping = {}
) {

  const response = await api.post(
    `/api/datasets/${datasetId}/kpis`,
    {
      semantic_mapping: semanticMapping,
    }
  );

  return response.data;
}


// =====================================================
// 8. RUN AI BUSINESS ANALYSIS
// =====================================================

export async function runAIAnalysis(
  datasetId,
  analysisData
) {

  const response = await api.post(

    `/api/datasets/${datasetId}/analyze`,

    {
      question: analysisData.question,

      enable_llm_agents:
        analysisData.enable_llm_agents ?? false,

      semantic_mapping:
        analysisData.semantic_mapping || {},

      target_column:
        analysisData.target_column || null,

      task_type:
        analysisData.task_type || null,

      feature_columns:
        analysisData.feature_columns || null,

      confirm_task:
        analysisData.confirm_task ?? false,

      metric_column:
        analysisData.metric_column || null,

      group_columns:
        analysisData.group_columns || null,

      date_column:
        analysisData.date_column || null,

      conversation_history:
        analysisData.conversation_history || [],
    },

    {
      timeout: 180000,
    }

  );

  return response.data;
}


// Check FastAPI backend and PostgreSQL status for Topbar.jsx
export async function getHealth() {
  const response = await api.get("/api/health");
  return response.data;
}

// Fetch live dataset counts, AI/ML totals, and recent activity for Dashboard.jsx
export async function getDashboardStats() {
  const response = await api.get("/api/dashboard/stats");
  return response.data;
}

// Fetch filtered analysis history across datasets for AnalysisHistory.jsx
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

// Delete a stored history record from PostgreSQL
export async function deleteHistoryItem(historyId) {
  const response = await api.delete(`/api/history/${historyId}`);
  return response.data;
}

// Fetch column names, detected types, and sample values for dropdowns
export async function getDatasetColumns(datasetId) {
  const response = await api.get(`/api/datasets/${datasetId}/columns`);
  return response.data;
}

// Fetch grouped chart points for InteractiveChart.jsx
export async function getChartData(datasetId, payload) {
  const response = await api.post(
    `/api/datasets/${datasetId}/chart-data`,
    payload
  );
  return response.data;
}

// Ask backend task_detector.py whether target column is regression or classification
export async function suggestMlTask(datasetId, targetColumn) {
  const response = await api.post(
    `/api/datasets/${datasetId}/ml/suggest-task`,
    { target_column: targetColumn }
  );
  return response.data;
}

// Train or compare ML models on backend Scikit-Learn pipeline
export async function trainMlModel(datasetId, payload) {
  const response = await api.post(
    `/api/datasets/${datasetId}/ml/train`,
    payload,
    { timeout: 180000 }
  );
  return response.data;
}

// Run single-row real-time prediction using saved .joblib pipeline
export async function predictMlRecord(datasetId, payload) {
  const response = await api.post(
    `/api/datasets/${datasetId}/ml/predict`,
    payload
  );
  return response.data;
}

// Run time-series forecasting for selected date and metric columns
export async function forecastMlMetric(datasetId, payload) {
  const response = await api.post(
    `/api/datasets/${datasetId}/ml/forecast`,
    payload
  );
  return response.data;
}

// Run K-Means clustering on backend to segment records
export async function segmentMlData(datasetId, payload) {
  const response = await api.post(
    `/api/datasets/${datasetId}/ml/segment`,
    payload
  );
  return response.data;
}

// Run Isolation Forest anomaly detection on backend
export async function detectMlAnomalies(datasetId, payload) {
  const response = await api.post(
    `/api/datasets/${datasetId}/ml/anomalies`,
    payload
  );
  return response.data;
}

// Build direct download URL for CSV, Excel, or PDF reports
export function getExportUrl(datasetId, format = "pdf") {
  return `${api.defaults.baseURL}/api/datasets/${datasetId}/export/${format}`;
}

export default api;
