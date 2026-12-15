import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { getHealth } from "../services/api";

const pageNames = {
  "/": "Dashboard",
  "/datasets": "Datasets",
  "/ai-analyst": "AI Analyst",
  "/visualizations": "Visualizations",
  "/kpis": "KPI Dashboard",
  "/ml-predictions": "ML Predictions",
  "/history": "Analysis History",
};

function Topbar({ selectedDatasetName = "" }) {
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
          wrap: "border-emerald-200 bg-emerald-50 text-emerald-700",
          dot: "bg-emerald-500",
          label: "API & DB connected",
        }
      : apiStatus === "offline"
        ? {
            wrap: "border-red-200 bg-red-50 text-red-700",
            dot: "bg-red-500",
            label: "Backend offline",
          }
        : {
            wrap: "border-slate-200 bg-slate-50 text-slate-600",
            dot: "bg-slate-400 animate-pulse",
            label: "Checking API...",
          };

  return (
    <header className="sticky top-0 z-30 flex h-20 items-center justify-between border-b border-slate-200 bg-white/95 px-5 backdrop-blur sm:px-8">
      <div>
        <p className="text-xs text-slate-500">
          Workspace / {pageName}
        </p>
        <h2 className="text-lg font-bold text-slate-900">
          {pageName}
        </h2>
      </div>

      <div className="flex items-center gap-3">
        {selectedDatasetName && (
          <div className="hidden rounded-full border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-medium text-indigo-700 md:block">
            Active: {selectedDatasetName}
          </div>
        )}

        <div
          className={`hidden items-center gap-2 rounded-full border px-3 py-2 text-xs font-medium sm:flex ${statusConfig.wrap}`}
        >
          <span className={`h-2 w-2 rounded-full ${statusConfig.dot}`} />
          {statusConfig.label}
        </div>

        <div className="flex h-10 w-10 items-center justify-center rounded-full bg-indigo-100 font-bold text-indigo-700">
          TG
        </div>
      </div>
    </header>
  );
}

export default Topbar;