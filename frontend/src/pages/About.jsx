import { BrainCircuit, Cpu, Database, LineChart, Sparkles, Workflow } from "lucide-react";
import BrandLogo from "../components/BrandLogo";
import founderImg from "../assets/founder.png";

const focusAreas = [
  {
    icon: BrainCircuit,
    title: "Artificial Intelligence & Machine Learning",
    description:
      "Developing intelligent systems that learn from data and solve real-world problems.",
    color: "bg-indigo-50 text-indigo-600 dark:bg-indigo-950/60 dark:text-indigo-400",
  },
  {
    icon: Sparkles,
    title: "Generative AI & Agentic AI",
    description:
      "Building AI agents, LLM-powered applications, automation workflows, and intelligent assistants.",
    color: "bg-violet-50 text-violet-600 dark:bg-violet-950/60 dark:text-violet-400",
  },
  {
    icon: LineChart,
    title: "Business Intelligence & Data Analytics",
    description:
      "Transforming raw business data into meaningful insights, reports, and actionable decisions.",
    color: "bg-emerald-50 text-emerald-600 dark:bg-emerald-950/60 dark:text-emerald-400",
  },
  {
    icon: Workflow,
    title: "AI-Powered Automation",
    description:
      "Creating solutions that simplify workflows, improve productivity, and reduce manual effort.",
    color: "bg-amber-50 text-amber-600 dark:bg-amber-950/60 dark:text-amber-400",
  },
  {
    icon: Cpu,
    title: "Software & AI Development",
    description:
      "Building scalable applications using Python, FastAPI, modern AI frameworks, and database technologies.",
    color: "bg-cyan-50 text-cyan-600 dark:bg-cyan-950/60 dark:text-cyan-400",
  },
];

export function AboutContent({ compact = false }) {
  return (
    <div className="space-y-8">
      {/* Founder Hero Card */}
      <section className="overflow-hidden rounded-3xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900 sm:p-10">
        <div className="grid items-center gap-8 lg:grid-cols-[260px_1fr]">
          <div className="flex flex-col items-center text-center">
            <div className="relative h-56 w-56 overflow-hidden rounded-full border-4 border-indigo-500/20 bg-amber-50 shadow-xl">
              <img
                src={founderImg}
                alt="Tejas Gaikwad — Founder of InsightForge AI"
                className="h-full w-full object-cover"
              />
            </div>
            <h3 className="mt-4 text-xl font-bold text-slate-900 dark:text-white">
              Tejas Gaikwad
            </h3>
            <p className="text-sm font-medium text-indigo-600 dark:text-indigo-400">
              Founder, InsightForge AI
            </p>
            <div className="mt-3 inline-flex items-center gap-1.5 rounded-full bg-indigo-50 px-3 py-1 text-xs font-semibold text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
              <Database size={13} />
              AI & Data Science Builder
            </div>
          </div>

          <div className="space-y-4 text-sm leading-7 text-slate-600 dark:text-slate-300 sm:text-base">
            <div className="inline-flex items-center gap-2 rounded-full border border-indigo-200 bg-indigo-50 px-3 py-1 text-xs font-semibold text-indigo-700 dark:border-indigo-800 dark:bg-indigo-950/60 dark:text-indigo-300">
              <Sparkles size={14} />
              About the Founder & Vision
            </div>

            <p>
              I am the Founder of <strong className="text-slate-900 dark:text-white">InsightForge AI</strong>,
              an emerging AI-focused technology initiative dedicated to building intelligent, data-driven
              solutions that help businesses make smarter decisions.
            </p>

            <p>
              My vision is to bridge the gap between Artificial Intelligence, Data Science, and real-world
              business challenges by developing innovative AI-powered applications, autonomous agents,
              and intelligent analytics platforms.
            </p>

            <p>
              Our vision is to make AI more practical, accessible, and impactful for businesses.
            </p>

            <div className="rounded-2xl border border-indigo-100 bg-gradient-to-r from-indigo-50 to-violet-50 p-4 dark:border-indigo-900/60 dark:from-indigo-950/50 dark:to-violet-950/50">
              <p className="font-bold text-indigo-900 dark:text-indigo-200">
                InsightForge AI – Turning Data into Intelligence. Transforming Ideas into Innovation.
              </p>
              <p className="mt-1 text-xs italic text-indigo-700 dark:text-indigo-300">
                Building the Future with Artificial Intelligence.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Focus Areas */}
      {!compact && (
        <section className="space-y-4">
          <div>
            <h3 className="text-xl font-bold text-slate-900 dark:text-white">
              At InsightForge AI, Our Focus Is On
            </h3>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
              Core pillars driving our autonomous analytics and AI engineering work.
            </p>
          </div>

          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {focusAreas.map((area) => {
              const Icon = area.icon;
              return (
                <div
                  key={area.title}
                  className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm transition hover:border-indigo-300 dark:border-slate-800 dark:bg-slate-900 dark:hover:border-indigo-700"
                >
                  <div className={`inline-flex rounded-xl p-3 ${area.color}`}>
                    <Icon size={22} />
                  </div>
                  <h4 className="mt-4 font-bold text-slate-900 dark:text-white">
                    {area.title}
                  </h4>
                  <p className="mt-2 text-sm leading-6 text-slate-600 dark:text-slate-400">
                    {area.description}
                  </p>
                </div>
              );
            })}
          </div>
        </section>
      )}
    </div>
  );
}

function About() {
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900 dark:text-white">
            About InsightForge AI
          </h2>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Meet the founder and learn about the mission behind InsightForge AI.
          </p>
        </div>
        <BrandLogo size={42} subtitle="Turning Data into Intelligence" />
      </div>
      <AboutContent />
    </div>
  );
}

export default About;
