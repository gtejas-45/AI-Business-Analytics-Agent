import { NavLink } from "react-router-dom";
import {
  BarChart3,
  Bot,
  BrainCircuit,
  CircleHelp,
  Clock3,
  Database,
  Info,
  LayoutDashboard,
  LogOut,
  Settings,
  ShieldCheck,
  TrendingUp,
  Wand2,
  X,
} from "lucide-react";
import BrandLogo from "./BrandLogo";

const baseNavigation = [
  { name: "Dashboard", path: "/", icon: LayoutDashboard },
  { name: "Datasets", path: "/datasets", icon: Database },
  { name: "Data Cleaning", path: "/cleaning", icon: Wand2 },
  { name: "AI Analyst", path: "/ai-analyst", icon: Bot },
  { name: "Visualizations", path: "/visualizations", icon: BarChart3 },
  { name: "KPI Dashboard", path: "/kpis", icon: TrendingUp },
  { name: "ML Predictions", path: "/ml-predictions", icon: BrainCircuit },
  { name: "Reports & History", path: "/history", icon: Clock3 },
];

function Sidebar({ user, onLogout, mobileOpen = false, onCloseMobile = () => {} }) {
  const navigation =
    user?.role === "admin"
      ? [...baseNavigation, { name: "Admin Portal", path: "/admin", icon: ShieldCheck }]
      : baseNavigation;

  const linkClass = ({ isActive }) =>
    `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
      isActive
        ? "bg-indigo-600 text-white shadow-sm"
        : "text-slate-400 hover:bg-white/5 hover:text-white"
    }`;

  return (
    <>
      {mobileOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-950/60 lg:hidden"
          onClick={onCloseMobile}
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-slate-950 text-white transition-transform duration-200 lg:translate-x-0 ${
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-20 items-center justify-between border-b border-white/10 px-5">
          <BrandLogo
            size={38}
            subtitle="AI Business Intelligence"
            titleClassName="text-base font-bold tracking-tight text-white"
            subtitleClassName="text-[11px] text-slate-400"
          />
          <button
            type="button"
            onClick={onCloseMobile}
            className="rounded-lg p-1 text-slate-400 hover:bg-white/10 lg:hidden"
          >
            <X size={18} />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-4 py-5">
          <p className="mb-2.5 px-3 text-[11px] font-semibold uppercase tracking-widest text-slate-500">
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
                  onClick={onCloseMobile}
                  className={linkClass}
                >
                  <Icon size={18} />
                  {item.name}
                </NavLink>
              );
            })}
          </nav>
        </div>

        <div className="space-y-1 border-t border-white/10 p-4">
          <NavLink to="/about" onClick={onCloseMobile} className={linkClass}>
            <Info size={18} />
            About Founder
          </NavLink>
          <NavLink to="/support" onClick={onCloseMobile} className={linkClass}>
            <CircleHelp size={18} />
            Help & Support
          </NavLink>
          <NavLink to="/settings" onClick={onCloseMobile} className={linkClass}>
            <Settings size={18} />
            Settings
          </NavLink>
          <button
            type="button"
            onClick={onLogout}
            className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium text-red-400 transition hover:bg-red-500/10 hover:text-red-300"
          >
            <LogOut size={18} />
            Logout
          </button>
        </div>
      </aside>
    </>
  );
}

export default Sidebar;
