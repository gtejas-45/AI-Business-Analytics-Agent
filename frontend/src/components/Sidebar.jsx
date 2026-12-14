import { NavLink } from "react-router-dom";
import { TrendingUp } from "lucide-react";
import {
  Activity,
  BarChart3,
  BrainCircuit,
  Clock3,
  Database,
  LayoutDashboard,
  Settings,
  Bot,
  ShieldCheck,
  CircleHelp,
} from "lucide-react";

const navigation = [
  { name: "Dashboard", path: "/", icon: LayoutDashboard },
  { name: "Datasets", path: "/datasets", icon: Database },
  { name: "AI Analyst", path: "/ai-analyst", icon: Bot },
  { name: "Visualizations", path: "/visualizations", icon: BarChart3 },
  { name: "KPI Dashboard", path: "/kpis", icon: TrendingUp },
  { name: "ML Predictions", path: "/ml-predictions", icon: BrainCircuit },
  { name: "Analysis History", path: "/history", icon: Clock3 },
];

function Sidebar() {
  return (
    <aside className="fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-slate-950 text-white">
      <div className="flex h-20 items-center gap-3 border-b border-white/10 px-6">
        <div className="rounded-xl bg-indigo-500 p-2.5">
          <BrainCircuit size={23} />
        </div>

        <div>
          <h1 className="text-lg font-bold">InsightForge</h1>
          <p className="text-xs text-slate-400">
            AI Business Intelligence
          </p>
        </div>
      </div>

      <div className="px-4 py-6">
        <p className="mb-3 px-3 text-xs font-semibold uppercase tracking-widest text-slate-500">
          Workspace
        </p>

        <nav className="space-y-1">
          {navigation.map((item) => {
            const Icon = item.icon;

            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === "/"}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-xl px-3 py-3 text-sm font-medium transition ${
                    isActive
                      ? "bg-indigo-500 text-white"
                      : "text-slate-400 hover:bg-white/5 hover:text-white"
                  }`
                }
              >
                <Icon size={19} />
                {item.name}
              </NavLink>
            );
          })}
        </nav>
      </div>

      <div className="mt-auto space-y-2 border-t border-white/10 p-4">
        <button
          type="button"
          className="flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm text-slate-400 hover:bg-white/5"
        >
          <Settings size={19} />
          Settings
        </button>

        <button
          type="button"
          className="flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm text-slate-400 hover:bg-white/5"
        >
          <CircleHelp size={19} />
          Help & Support
        </button>

        <div className="rounded-xl bg-white/5 p-4">
          <div className="flex items-center gap-2 text-sm font-semibold">
            <ShieldCheck size={17} className="text-emerald-400" />
            Secure workspace
          </div>
          <p className="mt-2 text-xs leading-5 text-slate-400">
            Your business analytics workspace is ready.
          </p>
        </div>
      </div>
    </aside>
  );
}

export default Sidebar;