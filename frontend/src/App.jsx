
import {
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";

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
import KPIDashboard from "./pages/KPIDashboard";

import {
  getDatasets,
  uploadDataset,
  getDatasetProfile,
} from "./services/api";


function AppContent() {

  // Application state
  const [datasets, setDatasets] = useState([]);

  const [selectedDatasetId, setSelectedDatasetId] =
    useState("");

  const [profile, setProfile] = useState(null);

  const [loading, setLoading] = useState(true);

  const [profileLoading, setProfileLoading] =
    useState(false);

  const [uploading, setUploading] = useState(false);

  const [error, setError] = useState("");

  const [profileError, setProfileError] = useState("");

  const [message, setMessage] = useState("");

  const fileInputRef = useRef(null);


  // Function 1: Load datasets from backend.
  const fetchDatasets = useCallback(async () => {

    try {

      setError("");

      const backendDatasets = await getDatasets();

      const formattedDatasets = backendDatasets.map(
        (dataset) => {

          const extension = dataset.filename
            .split(".")
            .pop()
            .toUpperCase();

          return {
            id: dataset.dataset_id,
            dataset_id: dataset.dataset_id,
            name: dataset.filename,
            filename: dataset.filename,
            type: extension,
            rows: dataset.rows,
            columns: dataset.columns,
            created_at: dataset.created_at,
          };
        }
      );

      setDatasets(formattedDatasets);

      return formattedDatasets;

    } catch (err) {

      console.error("Dataset loading error:", err);

      setError(
        err.response?.data?.detail ||
        "Unable to load datasets. Check the backend."
      );

      return [];

    } finally {

      setLoading(false);

    }

  }, []);


  // Function 2: Load profile for selected dataset.
  const fetchSelectedProfile = useCallback(
    async (datasetId) => {

      if (!datasetId) {
        setProfile(null);
        return;
      }

      try {

        setProfileLoading(true);

        setProfileError("");

        setProfile(null);

        const response = await getDatasetProfile(datasetId);

        // Backend returns the report inside profile_report.
        setProfile(response.profile_report);

      } catch (err) {

        console.error("Profile loading error:", err);

        setProfileError(
          err.response?.data?.detail ||
          "Unable to generate the dataset profile."
        );

      } finally {

        setProfileLoading(false);

      }

    },
    []
  );


  // Function 3: Load saved datasets when application starts.
  useEffect(() => {

    fetchDatasets();

  }, [fetchDatasets]);


  // Function 4: Automatically fetch profile when selection changes.
  useEffect(() => {

    if (selectedDatasetId) {
      fetchSelectedProfile(selectedDatasetId);
    } else {
      setProfile(null);
    }

  }, [selectedDatasetId, fetchSelectedProfile]);


  // Function 5: Select a dataset.
  function handleSelectDataset(datasetId) {

    setSelectedDatasetId(datasetId);

  }


  // Function 6: Open file picker.
  function openFilePicker() {

    fileInputRef.current?.click();

  }


  // Function 7: Upload dataset.
  async function handleFileUpload(event) {

    const file = event.target.files?.[0];

    if (!file) return;

    event.target.value = "";

    const extension = file.name
      .split(".")
      .pop()
      .toLowerCase();

    if (!["csv", "xls", "xlsx"].includes(extension)) {

      setError("Please select a CSV, XLS, or XLSX file.");

      return;
    }

    if (file.size > 20 * 1024 * 1024) {

      setError("File size must not exceed 20 MB.");

      return;
    }

    try {

      setUploading(true);

      setError("");

      setMessage("");

      const result = await uploadDataset(file);

      const refreshedDatasets = await fetchDatasets();

      // Automatically select the newly uploaded dataset.
      const uploadedDataset = refreshedDatasets.find(
        (dataset) => dataset.id === result.dataset_id
      );

      if (uploadedDataset) {

        setSelectedDatasetId(result.dataset_id);

      }

      setMessage(
        `${result.filename} uploaded successfully. ${result.rows} rows and ${result.columns} columns detected.`
      );

    } catch (err) {

      console.error("Upload error:", err);

      setError(
        err.response?.data?.detail ||
        "Dataset upload failed."
      );

    } finally {

      setUploading(false);

    }

  }


  return (

    <div className="min-h-screen bg-slate-50">

      <Sidebar />

      <div className="min-h-screen lg:ml-64">

        <Topbar />

        <main className="mx-auto max-w-7xl p-5 sm:p-8">

          {/* General application messages */}

          {error && (

            <div className="mb-5 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
              {error}
            </div>

          )}

          {message && (

            <div className="mb-5 rounded-xl border border-green-200 bg-green-50 p-4 text-sm text-green-700">
              {message}
            </div>

          )}

          {uploading && (

            <div className="mb-5 rounded-xl border border-indigo-200 bg-indigo-50 p-4 text-sm text-indigo-700">
              Uploading dataset...
            </div>

          )}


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
                  loading={loading}
                  uploading={uploading}
                  selectedDatasetId={selectedDatasetId}
                  onUploadClick={openFilePicker}
                  onSelectDataset={handleSelectDataset}
                  profile={profile}
                  profileLoading={profileLoading}
                  profileError={profileError}
                />
              }
            />

            <Route
  path="/kpis"
  element={<KPIDashboard datasets={datasets} />}
/>


           <Route
  path="/ai-analyst"
  element={<AIAnalyst datasets={datasets} />}
/>


           <Route
  path="/visualizations"
  element={
    <Visualizations
      datasets={datasets}
      selectedDatasetId={selectedDatasetId}
    />
  }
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
                  <h2 className="text-xl font-bold">
                    Page not found
                  </h2>

                  <p className="mt-2 text-sm text-slate-500">
                    The requested page does not exist.
                  </p>
                </div>
              }
            />

          </Routes>

        </main>

      </div>


      {/* Hidden file input */}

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
