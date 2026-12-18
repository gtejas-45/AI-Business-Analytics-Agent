import {
  ArrowRight,
  BarChart3,
  Bot,
  BrainCircuit,
  Database,
  FileDown,
  Lock,
  Mail,
  Moon,
  Phone,
  ShieldCheck,
  Sparkles,
  Sun,
  TrendingUp,
  Wand2,
} from "lucide-react";

import BrandLogo from "../components/BrandLogo";
import { AboutContent } from "./About";

const features = [
  {
    icon: Database,
    title: "Dataset Upload & Profiling",
    desc: "Upload any CSV or Excel file up to 20 MB. Inspect schema, data types, missing values, duplicates, and data previews instantly.",
    badge: "Store & Retrieve",
    color: "bg-blue-50 text-blue-600 dark:bg-blue-950/60 dark:text-blue-400",
  },
  {
    icon: Wand2,
    title: "AI & Statistical Data Cleaning",
    desc: "Separate Cleaning Studio powered by Groq AI with automatic statistical fallback. Fixes dirty strings, nulls, duplicates, and IQR outliers.",
    badge: "Groq AI + Fallback",
    color: "bg-teal-50 text-teal-600 dark:bg-teal-950/60 dark:text-teal-400",
  },
  {
    icon: Bot,
    title: "AI Business Analyst Chatbot",
    desc: "Ask natural-language questions and get direct, dataset-grounded answers, root-cause diagnostics, and executive recommendations.",
    badge: "Strict Dataset Q&A",
    color: "bg-indigo-50 text-indigo-600 dark:bg-indigo-950/60 dark:text-indigo-400",
  },
  {
    icon: BarChart3,
    title: "EDA & Interactive Charts",
    desc: "Hoverable Bar, Line, Scatter, and Distribution explorers plus automated correlation heatmaps, histograms, and boxplots.",
    badge: "Visual Insights",
    color: "bg-violet-50 text-violet-600 dark:bg-violet-950/60 dark:text-violet-400",
  },
  {
    icon: TrendingUp,
    title: "Smart Formatted KPI Dashboard",
    desc: "Auto-detects revenue, profit margin %, AOV, payroll, and domain metrics with Groq semantic mapping and proper unit formatting.",
    badge: "Business Metrics",
    color: "bg-emerald-50 text-emerald-600 dark:bg-emerald-950/60 dark:text-emerald-400",
  },
  {
    icon: BrainCircuit,
    title: "ML Correlation & 17+ Models",
    desc: "Inspect feature correlations, compare 9 regression & 8 classification algorithms, run live predictions, forecasts, K-Means, and anomaly checks.",
    badge: "Predictive AI",
    color: "bg-amber-50 text-amber-600 dark:bg-amber-950/60 dark:text-amber-400",
  },
];

function Landing({ darkMode, onToggleDarkMode, onRequireAuth }) {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      {/* Public Top Navigation Bar */}
      <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/90 backdrop-blur dark:border-slate-800 dark:bg-slate-950/90">
        <div className="mx-auto flex h-20 max-w-7xl items-center justify-between px-5 sm:px-8">
          <BrandLogo size={42} />

          <nav className="hidden items-center gap-6 text-sm font-medium text-slate-600 dark:text-slate-300 md:flex">
            <a href="#features" className="hover:text-indigo-600 dark:hover:text-indigo-400">
              Features
            </a>
            <a href="#workflow" className="hover:text-indigo-600 dark:hover:text-indigo-400">
              How It Works
            </a>
            <a href="#about" className="hover:text-indigo-600 dark:hover:text-indigo-400">
              About Founder
            </a>
            <a href="#support" className="hover:text-indigo-600 dark:hover:text-indigo-400">
              Help & Support
            </a>
          </nav>

          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={onToggleDarkMode}
              className="rounded-xl border border-slate-200 p-2.5 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
              title="Toggle theme"
            >
              {darkMode ? <Sun size={18} /> : <Moon size={18} />}
            </button>
            <button
              type="button"
              onClick={() => onRequireAuth("login", "")}
              className="rounded-xl border border-slate-200 px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => onRequireAuth("register", "")}
              className="rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm hover:bg-indigo-700"
            >
              Get Started
            </button>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="mx-auto max-w-7xl px-5 pb-14 pt-14 sm:px-8 lg:pt-20">
        <div className="rounded-3xl bg-gradient-to-br from-slate-900 via-indigo-950 to-violet-950 p-8 text-white shadow-2xl sm:p-12 lg:p-14">
          <div className="max-w-3xl space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full border border-indigo-400/30 bg-indigo-500/20 px-3.5 py-1.5 text-xs font-semibold text-indigo-200">
              <Sparkles size={14} />
              Multi-Agent AI · Automated Cleaning · Predictive ML · Executive Reports
            </div>

            <h1 className="text-3xl font-extrabold tracking-tight sm:text-5xl">
              Turn Raw Business Datasets into Clear Decisions in Minutes.
            </h1>

            <p className="text-base leading-7 text-slate-300 sm:text-lg">
              Upload any unknown CSV or Excel dataset. Clean missing values and outliers with Groq AI,
              ask direct questions in our dataset-grounded AI Analyst, inspect KPIs, benchmark 17+ ML
              models, and export executive PDF & Excel reports—all saved privately to your account.
            </p>

            <div className="flex flex-wrap gap-3 pt-2">
              <button
                type="button"
                onClick={() =>
                  onRequireAuth("register", "Create a free account to upload datasets and try all AI tools.")
                }
                className="inline-flex items-center gap-2 rounded-xl bg-indigo-500 px-6 py-3.5 text-sm font-bold text-white shadow-lg transition hover:bg-indigo-400"
              >
                Try InsightForge AI Now
                <ArrowRight size={17} />
              </button>

              <button
                type="button"
                onClick={() =>
                  onRequireAuth("login", "Sign in with your email and password to open your saved workspace.")
                }
                className="inline-flex items-center gap-2 rounded-xl border border-white/20 bg-white/10 px-6 py-3.5 text-sm font-semibold text-white transition hover:bg-white/20"
              >
                <Lock size={16} />
                Sign In to Existing Account
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* Interactive Features Grid (Clicking any card prompts Sign In!) */}
      <section id="features" className="mx-auto max-w-7xl px-5 py-12 sm:px-8">
        <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
          <div>
            <h2 className="text-2xl font-bold sm:text-3xl">
              Explore Platform Capabilities
            </h2>
            <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
              Click any module below to try it. Sign in is required so your datasets and history stay securely stored.
            </p>
          </div>
          <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700 dark:border-emerald-900 dark:bg-emerald-950/60 dark:text-emerald-300">
            <ShieldCheck size={14} />
            Private User Workspaces & History
          </span>
        </div>

        <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {features.map((feat) => {
            const Icon = feat.icon;
            return (
              <button
                key={feat.title}
                type="button"
                onClick={() =>
                  onRequireAuth(
                    "login",
                    `Sign in required to try "${feat.title}" and store your results.`
                  )
                }
                className="group flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-6 text-left shadow-sm transition hover:-translate-y-0.5 hover:border-indigo-400 hover:shadow-md dark:border-slate-800 dark:bg-slate-900 dark:hover:border-indigo-600"
              >
                <div>
                  <div className="flex items-center justify-between">
                    <div className={`rounded-xl p-3 ${feat.color}`}>
                      <Icon size={22} />
                    </div>
                    <span className="rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-semibold text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                      {feat.badge}
                    </span>
                  </div>
                  <h3 className="mt-4 text-lg font-bold text-slate-900 dark:text-white">
                    {feat.title}
                  </h3>
                  <p className="mt-2 text-sm leading-6 text-slate-500 dark:text-slate-400">
                    {feat.desc}
                  </p>
                </div>

                <div className="mt-5 flex items-center gap-1.5 text-xs font-bold text-indigo-600 group-hover:translate-x-0.5 dark:text-indigo-400">
                  <span>Sign in to launch module</span>
                  <ArrowRight size={14} />
                </div>
              </button>
            );
          })}
        </div>
      </section>

      {/* How It Works Pipeline */}
      <section id="workflow" className="mx-auto max-w-7xl px-5 py-12 sm:px-8">
        <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:p-10">
          <h2 className="text-2xl font-bold">How InsightForge AI Works</h2>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            End-to-end automated workflow for any unknown business dataset.
          </p>
          <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { step: "01", title: "Sign In & Upload", desc: "Create your account with your purpose, then upload CSV or Excel data." },
              { step: "02", title: "AI Auto-Clean", desc: "Groq AI or statistical rules normalize text, fill nulls, and cap outliers." },
              { step: "03", title: "Analyze, KPIs & ML", desc: "Ask questions in AI Analyst, check formatted KPIs, and train ML models." },
              { step: "04", title: "Export & Manage", desc: "Download executive PDF/Excel/CSV reports or delete stored data anytime." },
            ].map((item) => (
              <div
                key={item.step}
                className="rounded-2xl border border-slate-100 bg-slate-50 p-5 dark:border-slate-800 dark:bg-slate-800/40"
              >
                <span className="text-xs font-extrabold text-indigo-600 dark:text-indigo-400">
                  STEP {item.step}
                </span>
                <h3 className="mt-2 font-bold">{item.title}</h3>
                <p className="mt-1.5 text-xs leading-5 text-slate-500 dark:text-slate-400">
                  {item.desc}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* About Founder Section */}
      <section id="about" className="mx-auto max-w-7xl px-5 py-12 sm:px-8">
        <AboutContent />
      </section>

      {/* Support & Footer */}
      <footer id="support" className="border-t border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
        <div className="mx-auto flex max-w-7xl flex-col justify-between gap-6 px-5 py-10 sm:flex-row sm:items-center sm:px-8">
          <BrandLogo
            size={38}
            subtitle="Owner: Tejas Gaikwad · Turning Data into Intelligence."
          />
          <div className="flex flex-wrap gap-4 text-sm">
            <a
              href="mailto:tejgaikwad45@gmail.com"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-200 px-4 py-2 font-medium hover:border-indigo-400 dark:border-slate-700"
            >
              <Mail size={16} className="text-indigo-600 dark:text-indigo-400" />
              tejgaikwad45@gmail.com
            </a>
            <a
              href="tel:+918623086119"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-200 px-4 py-2 font-medium hover:border-indigo-400 dark:border-slate-700"
            >
              <Phone size={16} className="text-emerald-600 dark:text-emerald-400" />
              +91 8623086119
            </a>
            <button
              type="button"
              onClick={() => onRequireAuth("login", "")}
              className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 font-semibold text-white hover:bg-indigo-700"
            >
              <FileDown size={16} />
              Open Workspace
            </button>
          </div>
        </div>
      </footer>
    </div>
  );
}

export default Landing;
