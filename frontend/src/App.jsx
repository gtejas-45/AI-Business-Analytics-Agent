import { useRef, useState } from "react";
import {
  BrowserRouter,
  Routes,
  Route,
} from "react-router-dom";

import Sidebar from "./components/Sidebar";
import Topbar from "./components/Topbar";

import Dashboard from "./pages/Dashboard";
import Datasets from "./pages/Datasets";
import AIAnalyst from "./pages/AIAnalyst";
import Visualizations from "./pages/Visualizations";
import MLPredictions from "./pages/MLPredictions";
import AnalysisHistory from "./pages/AnalysisHistory";

function AppContent() {
  const [datasets, setDatasets] = useState([]);
  const fileInputRef = useRef(null);

  function openFilePicker() {
    fileInputRef.current?.click();
  }

  function handleFileUpload(event) {
    const file = event.target.files?.[0];

    if (!file) {
      return;
    }

    const extension = file.name.split(".").pop().toLowerCase();

    if (!["csv", "xls", "xlsx"].includes(extension)) {
      alert("Please select a CSV, XLS, or XLSX file.");
      event.target.value = "";
      return;
    }

    const newDataset = {
      id: crypto.randomUUID(),
      name: file.name,
      size:
        file.size < 1024 * 1024
          ? `${(file.size / 1024).toFixed(1)} KB`
          : `${(file.size / (1024 * 1024)).toFixed(2)} MB`,
      type: extension.toUpperCase(),
      file: file,
    };

    setDatasets((previousDatasets) => [
      ...previousDatasets,
      newDataset,
    ]);

    alert(`${file.name} selected successfully!`);

    // Allow the same file to be selected again later.
    event.target.value = "";
  }

  function deleteDataset(datasetId) {
    setDatasets((previousDatasets) =>
      previousDatasets.filter(
        (dataset) => dataset.id !== datasetId
      )
    );
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <Sidebar />

      <div className="min-h-screen lg:ml-64">
        <Topbar />

        <main className="mx-auto max-w-7xl p-5 sm:p-8">
          <Routes>
            <Route
              path="/"
              element={
                <Dashboard
                  datasets={datasets}
                  onUploadClick={openFilePicker}
                />
              }
            />

            <Route
              path="/datasets"
              element={
                <Datasets
                  datasets={datasets}
                  onUploadClick={openFilePicker}
                  onDelete={deleteDataset}
                />
              }
            />

            <Route path="/ai-analyst" element={<AIAnalyst />} />

            <Route
              path="/visualizations"
              element={<Visualizations />}
            />

            <Route
              path="/ml-predictions"
              element={<MLPredictions />}
            />

            <Route
              path="/history"
              element={<AnalysisHistory />}
            />

            <Route
              path="*"
              element={
                <div className="rounded-xl bg-white p-10 text-center">
                  <h2 className="text-xl font-bold">Page not found</h2>
                  <p className="mt-2 text-sm text-slate-500">
                    The requested page does not exist.
                  </p>
                </div>
              }
            />
          </Routes>
        </main>
      </div>

      <input
        ref={fileInputRef}
        type="file"
        accept=".csv,.xls,.xlsx"
        className="hidden"
        onChange={handleFileUpload}
      />
    </div>
  );
}

function App() {
  return (
    <BrowserRouter>
      <AppContent />
    </BrowserRouter>
  );
}

export default App;