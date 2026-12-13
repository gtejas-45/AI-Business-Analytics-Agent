import { useNavigate } from "react-router-dom";
import {
  Activity,
  BarChart3,
  Bot,
  BrainCircuit,
  Clock3,
  Database,
  FileSpreadsheet,
  Plus,
  Sparkles,
  Upload,
} from "lucide-react";

import MetricCard from "../components/MetricCard";
import QuickAction from "../components/QuickAction";

function Dashboard({ datasets, onUploadClick }) {
  const navigate = useNavigate();

  return (
    <div className="space-y-8">
      <section className="flex flex-col justify-between gap-5 md:flex-row md:items-center">
        <div>
          <div className="mb-2 flex items-center gap-2 text-sm font-medium text-indigo-600">
            <Sparkles size={16} />
            AI-powered business intelligence
          </div>

          <h2 className="text-3xl font-bold tracking-tight">
            Welcome to InsightForge AI
          </h2>

          <p className="mt-2 text-sm text-slate-500">
            Turn your business data into meaningful decisions.
          </p>
        </div>

        <button
          type="button"
          onClick={onUploadClick}
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-semibold text-white shadow-lg hover:bg-indigo-700"
        >
          <Plus size={18} />
          Upload Dataset
        </button>
      </section>

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          title="Total Datasets"
          value={datasets.length}
          subtitle="Datasets selected in this session"
          icon={Database}
          iconColor="bg-blue-50 text-blue-600"
        />

        <MetricCard
          title="Analyses Completed"
          value="0"
          subtitle="Your analysis activity"
          icon={Activity}
          iconColor="bg-violet-50 text-violet-600"
        />

        <MetricCard
          title="AI Insights"
          value="0"
          subtitle="Business insights generated"
          icon={Sparkles}
          iconColor="bg-amber-50 text-amber-600"
        />

        <MetricCard
          title="ML Predictions"
          value="0"
          subtitle="Prediction jobs completed"
          icon={BrainCircuit}
          iconColor="bg-emerald-50 text-emerald-600"
        />
      </section>

      <section className="grid gap-6 xl:grid-cols-3">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm xl:col-span-2">
          <div className="mb-5 flex items-center justify-between">
            <div>
              <h3 className="font-bold">Upload your business data</h3>
              <p className="mt-1 text-sm text-slate-500">
                Select a CSV or Excel dataset to get started.
              </p>
            </div>

            <FileSpreadsheet className="text-indigo-600" size={24} />
          </div>

          <button
            type="button"
            onClick={onUploadClick}
            className="flex w-full flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 bg-slate-50 px-5 py-10 text-center transition hover:border-indigo-400 hover:bg-indigo-50/40"
          >
            <div className="mb-4 rounded-2xl bg-indigo-100 p-4 text-indigo-600">
              <Upload size={28} />
            </div>

            <p className="font-semibold">Click to select your dataset</p>
            <p className="mt-2 text-sm text-slate-500">
              Supported formats: CSV, XLS, XLSX
            </p>
            <span className="mt-4 rounded-lg bg-white px-4 py-2 text-sm font-semibold text-indigo-600 shadow-sm">
              Browse Files
            </span>
          </button>

          <p className="mt-4 text-xs text-slate-500">
            {datasets.length} dataset(s) selected in this session.
          </p>
        </div>

        <div className="rounded-2xl bg-gradient-to-br from-indigo-600 to-violet-700 p-6 text-white shadow-lg">
          <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-xl bg-white/15">
            <Bot size={27} />
          </div>

          <p className="text-sm text-indigo-100">
            Your AI business assistant
          </p>

          <h3 className="mt-2 text-2xl font-bold">
            Ask questions. Discover insights.
          </h3>

          <p className="mt-3 text-sm leading-6 text-indigo-100">
            Analyze performance, identify unusual patterns, understand
            business risks, and get actionable recommendations.
          </p>

          <button
            type="button"
            onClick={() => navigate("/ai-analyst")}
            className="mt-6 w-full rounded-xl bg-white px-4 py-3 text-sm font-bold text-indigo-700 hover:bg-indigo-50"
          >
            Open AI Analyst →
          </button>
        </div>
      </section>

      <section className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h3 className="font-bold">Recent Activity</h3>
          <p className="mt-1 text-sm text-slate-500">
            Your latest workspace activities
          </p>

          <div className="flex flex-col items-center py-10 text-center">
            <Clock3 size={30} className="text-slate-400" />
            <p className="mt-4 text-sm font-semibold">
              No recent activity
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Your analysis history will appear here.
            </p>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h3 className="font-bold">Quick Actions</h3>
          <p className="mt-1 text-sm text-slate-500">
            Start working with your data
          </p>

          <div className="mt-5 space-y-3">
            <QuickAction
              icon={Database}
              title="Explore Datasets"
              description="View and manage your datasets"
              onClick={() => navigate("/datasets")}
            />

            <QuickAction
              icon={Bot}
              title="Ask AI Analyst"
              description="Ask questions about your business"
              onClick={() => navigate("/ai-analyst")}
            />

            <QuickAction
              icon={BarChart3}
              title="View Visualizations"
              description="Explore business charts and trends"
              onClick={() => navigate("/visualizations")}
            />
          </div>
        </div>
      </section>

      <footer className="border-t border-slate-200 py-5 text-center text-xs text-slate-400">
        InsightForge AI · Autonomous Multi-Agent Business Intelligence Platform
      </footer>
    </div>
  );
}

export default Dashboard;