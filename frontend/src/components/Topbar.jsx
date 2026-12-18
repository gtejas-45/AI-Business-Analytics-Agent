import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { Menu, Moon, Sun } from "lucide-react";
import { getHealth } from "../services/api";

const pageNames = {
  "/": "Dashboard",
  "/datasets": "Datasets",
  "/cleaning": "Data Cleaning Studio",
  "/ai-analyst": "AI Analyst",
  "/visualizations": "Visualizations",
  "/kpis": "KPI Dashboard",
  "/ml-predictions": "ML Predictions",
  "/history": "Reports & History",
  "/admin": "Admin Portal",
  "/about": "About Founder",
  "/support": "Help & Support",
  "/settings": "Settings",
};

function Topbar({
  selectedDatasetName = "",
  user,
  darkMode,
  onToggleDarkMode,
  onOpenMobileMenu,
}) {
  const location = useLocation();
  const pageName = pageNames[location.pathname] || "Workspace";
  const [apiStatus, setApiStatus] = useState("checking");

  useEffect(() => {
    let active = true;
    getHealth()
      .then(() => {
        if (active) setApiStatus("connected");
      })
      .catch(() => {
        if (active) setApiStatus("offline");
      });
    return () => {
      active = false;
    };
  }, [location.pathname]);

  const statusConfig =
    apiStatus === "connected"
      ? {
          wrap: "border-emerald-200 bg-emerald-50 text-emerald-700 dark:border-emerald-900 dark:bg-emerald-950/50 dark:text-emerald-300",
          dot: "bg-emerald-500",
          label: "API & DB connected",
        }
      : apiStatus === "offline"
        ? {
            wrap: "border-red-200 bg-red-50 text-red-700 dark:border-red-900 dark:bg-red-950/50 dark:text-red-300",
            dot: "bg-red-500",
            label: "Backend offline",
          }
        : {
            wrap: "border-slate-200 bg-slate-50 text-slate-600 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300",
            dot: "bg-slate-400 animate-pulse",
            label: "Checking API...",
          };

  const initials = (user?.full_name || "U")
    .split(" ")
    .map((p) => p[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  return (
    <header className="sticky top-0 z-30 flex h-20 items-center justify-between border-b border-slate-200 bg-white/95 px-5 backdrop-blur dark:border-slate-800 dark:bg-slate-900/95 sm:px-8">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          className="rounded-xl border border-slate-200 p-2 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 lg:hidden"
          aria-label="Open navigation"
        >
          <Menu size={20} />
        </button>

        <div>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Workspace / {pageName}
          </p>
          <h2 className="text-lg font-bold text-slate-900 dark:text-white">
            {pageName}
          </h2>
        </div>
      </div>

      <div className="flex items-center gap-3">
        {selectedDatasetName && (
          <div className="hidden rounded-full border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-medium text-indigo-700 dark:border-indigo-800 dark:bg-indigo-950/60 dark:text-indigo-300 md:block">
            Active: {selectedDatasetName}
          </div>
        )}

        <div
          className={`hidden items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-medium sm:flex ${statusConfig.wrap}`}
        >
          <span className={`h-2 w-2 rounded-full ${statusConfig.dot}`} />
          {statusConfig.label}
        </div>

        <button
          type="button"
          onClick={onToggleDarkMode}
          className="rounded-xl border border-slate-200 p-2 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
          title="Toggle Dark / Light Mode"
        >
          {darkMode ? <Sun size={17} /> : <Moon size={17} />}
        </button>

        <div className="flex items-center gap-2.5">
          <div className="hidden text-right sm:block">
            <p className="text-xs font-bold text-slate-800 dark:text-white">
              {user?.full_name || "User"}
            </p>
            <p className="text-[10px] uppercase tracking-wide text-indigo-600 dark:text-indigo-400">
              {user?.role === "admin" ? "Admin" : "Member"}
            </p>
          </div>
          <div className="flex h-10 w-10 items-center justify-center rounded-full bg-indigo-100 text-sm font-bold text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
            {initials}
          </div>
        </div>
      </div>
    </header>
  );
}

export default Topbar;
