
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
    },

    {
      timeout: 180000,
    }

  );

  return response.data;
}


// =====================================================
// DEFAULT AXIOS CLIENT
// =====================================================

export default api;
