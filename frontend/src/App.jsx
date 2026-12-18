import {
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";

import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
} from "react-router-dom";

import Sidebar from "./components/Sidebar";
import Topbar from "./components/Topbar";

import About from "./pages/About";
import AdminPortal from "./pages/AdminPortal";
import AIAnalyst from "./pages/AIAnalyst";
import AnalysisHistory from "./pages/AnalysisHistory";
import AuthModal from "./pages/AuthModal";
import Dashboard from "./pages/Dashboard";
import DataCleaning from "./pages/DataCleaning";
import Datasets from "./pages/Datasets";
import KPIDashboard from "./pages/KPIDashboard";
import Landing from "./pages/Landing";
import MLPredictions from "./pages/MLPredictions";
import Settings from "./pages/Settings";
import Support from "./pages/Support";
import Visualizations from "./pages/Visualizations";

import {
  clearAuthSession,
  getDatasetProfile,
  getDatasets,
  getMe,
  getStoredToken,
  setAuthSession,
  updateMe,
  uploadDataset,
  USER_STORAGE_KEY,
} from "./services/api";

const DARK_MODE_KEY = "insightforge_dark_mode";
const DEFAULT_LLM_KEY = "insightforge_default_llm";

function AppContent() {
  // Authentication & Preferences state
  const [token, setToken] = useState(() => getStoredToken());
  const [user, setUser] = useState(() => {
    try {
      const raw = localStorage.getItem(USER_STORAGE_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  });
  const [authModal, setAuthModal] = useState({
    open: false,
    mode: "login",
    reason: "",
  });

  const [darkMode, setDarkMode] = useState(() => {
    return localStorage.getItem(DARK_MODE_KEY) === "true";
  });
  const [defaultUseLlm, setDefaultUseLlm] = useState(() => {
    return localStorage.getItem(DEFAULT_LLM_KEY) === "true";
  });
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  // Workspace datasets & profile state
  const [datasets, setDatasets] = useState([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState("");
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [profileLoading, setProfileLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [profileError, setProfileError] = useState("");
  const [message, setMessage] = useState("");

  const fileInputRef = useRef(null);

  // Apply Tailwind dark class to <html> element
  useEffect(() => {
    const root = document.documentElement;
    if (darkMode) {
      root.classList.add("dark");
    } else {
      root.classList.remove("dark");
    }
    localStorage.setItem(DARK_MODE_KEY, String(darkMode));
  }, [darkMode]);

  // Listen for 401 unauthorized events from Axios interceptor
  useEffect(() => {
    function handleUnauthorized() {
      setToken("");
      setUser(null);
      setDatasets([]);
      setSelectedDatasetId("");
      setProfile(null);
      setAuthModal({
        open: true,
        mode: "login",
        reason: "Your session expired. Please sign in again.",
      });
    }
    window.addEventListener("insightforge:unauthorized", handleUnauthorized);
    return () => {
      window.removeEventListener("insightforge:unauthorized", handleUnauthorized);
    };
  }, []);

  // Refresh user profile from backend when token is present
  useEffect(() => {
    if (!token) return;
    let active = true;
    getMe()
      .then((res) => {
        if (!active) return;
        setUser(res.user);
        setAuthSession(token, res.user);
        if (res.user?.preferences) {
          if (typeof res.user.preferences.dark_mode === "boolean") {
            setDarkMode(res.user.preferences.dark_mode);
          }
          if (typeof res.user.preferences.default_use_llm === "boolean") {
            setDefaultUseLlm(res.user.preferences.default_use_llm);
          }
        }
      })
      .catch(() => {
        // Handled by 401 interceptor if token invalid
      });
    return () => {
      active = false;
    };
  }, [token]);

  const fetchDatasets = useCallback(async () => {
    if (!getStoredToken()) return [];
    try {
      setLoading(true);
      setError("");
      const backendDatasets = await getDatasets();
      const formattedDatasets = backendDatasets.map((dataset) => {
        const extension = dataset.filename.split(".").pop().toUpperCase();
        return {
          id: dataset.dataset_id,
          dataset_id: dataset.dataset_id,
          name: dataset.filename,
          filename: dataset.filename,
          type: extension,
          rows: dataset.rows,
          columns: dataset.columns,
          is_cleaned: Boolean(dataset.is_cleaned),
          cleaning_summary: dataset.cleaning_summary,
          created_at: dataset.created_at,
        };
      });
      setDatasets(formattedDatasets);
      return formattedDatasets;
    } catch (err) {
      setError(
        err.response?.data?.detail || "Unable to load datasets. Check the backend."
      );
      return [];
    } finally {
      setLoading(false);
    }
  }, []);

  const fetchSelectedProfile = useCallback(async (datasetId) => {
    if (!datasetId || !getStoredToken()) {
      setProfile(null);
      return;
    }
    try {
      setProfileLoading(true);
      setProfileError("");
      setProfile(null);
      const response = await getDatasetProfile(datasetId);
      setProfile(response.profile_report);
    } catch (err) {
      setProfileError(
        err.response?.data?.detail || "Unable to generate the dataset profile."
      );
    } finally {
      setProfileLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!token) return;
    let active = true;
    async function initDatasets() {
      if (active) {
        await fetchDatasets();
      }
    }
    initDatasets();
    return () => {
      active = false;
    };
  }, [token, fetchDatasets]);

  useEffect(() => {
    if (!selectedDatasetId || !token) return;
    let active = true;
    async function initProfile() {
      if (active) {
        await fetchSelectedProfile(selectedDatasetId);
      }
    }
    initProfile();
    return () => {
      active = false;
    };
  }, [selectedDatasetId, token, fetchSelectedProfile]);

  function handleAuthSuccess(newToken, newUser) {
    setAuthSession(newToken, newUser);
    setToken(newToken);
    setUser(newUser);
    setAuthModal({ open: false, mode: "login", reason: "" });
    if (newUser?.preferences) {
      if (typeof newUser.preferences.dark_mode === "boolean") {
        setDarkMode(newUser.preferences.dark_mode);
      }
      if (typeof newUser.preferences.default_use_llm === "boolean") {
        setDefaultUseLlm(newUser.preferences.default_use_llm);
      }
    }
  }

  function handleLogout() {
    clearAuthSession();
    setToken("");
    setUser(null);
    setDatasets([]);
    setSelectedDatasetId("");
    setProfile(null);
    setMessage("");
    setError("");
  }

  function handleToggleDarkMode() {
    const next = !darkMode;
    setDarkMode(next);
    if (token) {
      updateMe({ preferences: { dark_mode: next, default_use_llm: defaultUseLlm } }).catch(() => {});
    }
  }

  function handleToggleDefaultLlm() {
    const next = !defaultUseLlm;
    setDefaultUseLlm(next);
    localStorage.setItem(DEFAULT_LLM_KEY, String(next));
    if (token) {
      updateMe({ preferences: { dark_mode: darkMode, default_use_llm: next } }).catch(() => {});
    }
  }

  function handleSelectDataset(datasetId) {
    setSelectedDatasetId(datasetId);
    if (!datasetId) setProfile(null);
  }

  function openFilePicker() {
    fileInputRef.current?.click();
  }

  async function handleFileUpload(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    event.target.value = "";

    const extension = file.name.split(".").pop().toLowerCase();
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
      const uploadedDataset = refreshedDatasets.find((d) => d.id === result.dataset_id);
      if (uploadedDataset) {
        setSelectedDatasetId(result.dataset_id);
      }

      setMessage(
        `${result.filename} uploaded successfully. ${result.rows} rows and ${result.columns} columns detected.`
      );
    } catch (err) {
      setError(err.response?.data?.detail || "Dataset upload failed.");
    } finally {
      setUploading(false);
    }
  }

  // Unauthenticated Public Experience: Landing Showcase + Sign In Gate
  if (!token || !user) {
    return (
      <>
        <Landing
          darkMode={darkMode}
          onToggleDarkMode={handleToggleDarkMode}
          onRequireAuth={(mode = "login", reason = "") =>
            setAuthModal({ open: true, mode, reason })
          }
        />
        {authModal.open && (
          <AuthModal
            initialMode={authModal.mode}
            reasonMessage={authModal.reason}
            onSuccess={handleAuthSuccess}
            onClose={() => setAuthModal({ open: false, mode: "login", reason: "" })}
          />
        )}
      </>
    );
  }

  const activeDataset = datasets.find(
    (d) => (d.dataset_id || d.id) === selectedDatasetId
  );

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      <Sidebar
        user={user}
        onLogout={handleLogout}
        mobileOpen={mobileMenuOpen}
        onCloseMobile={() => setMobileMenuOpen(false)}
      />

      <div className="min-h-screen lg:ml-64">
        <Topbar
          selectedDatasetName={activeDataset?.name || ""}
          user={user}
          darkMode={darkMode}
          onToggleDarkMode={handleToggleDarkMode}
          onOpenMobileMenu={() => setMobileMenuOpen(true)}
        />

        <main className="mx-auto max-w-7xl p-5 sm:p-8">
          {error && (
            <div className="mb-5 flex items-center justify-between gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700 dark:border-red-900 dark:bg-red-950/50 dark:text-red-300">
              <span>{error}</span>
              <button
                type="button"
                onClick={() => setError("")}
                className="rounded-lg px-2 py-1 text-xs font-semibold hover:bg-red-100 dark:hover:bg-red-900"
              >
                Dismiss
              </button>
            </div>
          )}

          {message && (
            <div className="mb-5 flex items-center justify-between gap-3 rounded-xl border border-green-200 bg-green-50 p-4 text-sm text-green-700 dark:border-green-900 dark:bg-green-950/50 dark:text-green-300">
              <span>{message}</span>
              <button
                type="button"
                onClick={() => setMessage("")}
                className="rounded-lg px-2 py-1 text-xs font-semibold hover:bg-green-100 dark:hover:bg-green-900"
              >
                Dismiss
              </button>
            </div>
          )}

          {uploading && (
            <div className="mb-5 rounded-xl border border-indigo-200 bg-indigo-50 p-4 text-sm text-indigo-700 dark:border-indigo-900 dark:bg-indigo-950/50 dark:text-indigo-300">
              Uploading dataset and validating schema...
            </div>
          )}

          <Routes>
            <Route
              path="/"
              element={
                <Dashboard
                  user={user}
                  datasets={datasets}
                  datasetsLoading={loading}
                  selectedDatasetId={selectedDatasetId}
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
                  onDatasetsChanged={fetchDatasets}
                  profile={profile}
                  profileLoading={profileLoading}
                  profileError={profileError}
                />
              }
            />

            <Route
              path="/cleaning"
              element={
                <DataCleaning
                  datasets={datasets}
                  selectedDatasetId={selectedDatasetId}
                  defaultUseLlm={defaultUseLlm}
                  onDatasetCleaned={fetchDatasets}
                />
              }
            />

            <Route
              path="/kpis"
              element={
                <KPIDashboard
                  datasets={datasets}
                  selectedDatasetId={selectedDatasetId}
                  defaultUseLlm={defaultUseLlm}
                />
              }
            />

            <Route
              path="/ai-analyst"
              element={
                <AIAnalyst
                  datasets={datasets}
                  selectedDatasetId={selectedDatasetId}
                  defaultUseLlm={defaultUseLlm}
                />
              }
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
              element={
                <MLPredictions
                  datasets={datasets}
                  selectedDatasetId={selectedDatasetId}
                />
              }
            />

            <Route
              path="/history"
              element={
                <AnalysisHistory
                  datasets={datasets}
                  selectedDatasetId={selectedDatasetId}
                  onDatasetsChanged={fetchDatasets}
                />
              }
            />

            <Route
              path="/admin"
              element={
                user.role === "admin" ? <AdminPortal /> : <Navigate to="/" replace />
              }
            />

            <Route path="/about" element={<About />} />
            <Route path="/support" element={<Support />} />
            <Route
              path="/settings"
              element={
                <Settings
                  user={user}
                  onUserUpdated={(updated) => {
                    setUser(updated);
                    setAuthSession(token, updated);
                  }}
                  darkMode={darkMode}
                  onToggleDarkMode={handleToggleDarkMode}
                  defaultUseLlm={defaultUseLlm}
                  onToggleDefaultUseLlm={handleToggleDefaultLlm}
                  onLogout={handleLogout}
                />
              }
            />

            <Route
              path="*"
              element={
                <div className="rounded-xl bg-white p-10 text-center dark:bg-slate-900">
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
