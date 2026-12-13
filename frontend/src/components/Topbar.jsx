import { useLocation } from "react-router-dom";

const pageNames = {
  "/": "Dashboard",
  "/datasets": "Datasets",
  "/ai-analyst": "AI Analyst",
  "/visualizations": "Visualizations",
  "/ml-predictions": "ML Predictions",
  "/history": "Analysis History",
};

function Topbar() {
  const location = useLocation();
  const pageName = pageNames[location.pathname] || "Workspace";

  return (
    <header className="sticky top-0 z-30 flex h-20 items-center justify-between border-b border-slate-200 bg-white/95 px-5 sm:px-8">
      <div>
        <p className="text-xs text-slate-500">
          Workspace / Overview
        </p>
        <h2 className="text-lg font-bold text-slate-900">
          {pageName}
        </h2>
      </div>

      <div className="flex items-center gap-3">
        <div className="hidden items-center gap-2 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs font-medium text-emerald-700 sm:flex">
          <span className="h-2 w-2 rounded-full bg-emerald-500" />
          Workspace ready
        </div>

        <div className="flex h-10 w-10 items-center justify-center rounded-full bg-indigo-100 font-bold text-indigo-700">
          TG
        </div>
      </div>
    </header>
  );
}

export default Topbar;