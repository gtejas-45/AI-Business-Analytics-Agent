import {
  CheckCircle2,
  HelpCircle,
  Mail,
  MessageSquare,
  Phone,
  ShieldCheck,
  Sparkles,
  User,
} from "lucide-react";

const faqs = [
  {
    q: "How does Groq AI work with the automatic fallback?",
    a: "In Data Cleaning, KPI Dashboard, and AI Business Analyst, you can toggle Groq AI ON or OFF. If Groq AI is enabled and hits a rate/token limit or becomes temporarily unavailable, InsightForge AI automatically switches to its built-in Python statistical and dataset Q&A engine so your workflow never breaks.",
  },
  {
    q: "Which dataset formats are supported?",
    a: "You can upload CSV, XLS, and XLSX files up to 20 MB. Any unknown dataset structure is supported—columns are profiled, cleaned, charted, and modeled automatically.",
  },
  {
    q: "Is my uploaded data kept private?",
    a: "Yes. Every dataset, cleaned file, chart, ML model, and analysis history record is scoped strictly to your logged-in account. Administrators only see anonymized operational logs (which agent or analysis type ran and your stated purpose)—never your raw data rows or chat queries.",
  },
  {
    q: "How do I delete my datasets or history?",
    a: "Visit Datasets or Reports & History to delete individual history records, clear all history, or permanently remove a dataset along with its cleaned files, charts, and trained models.",
  },
];

function Support() {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-slate-900 dark:text-white">
          Help & Support
        </h2>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Direct platform owner contact, troubleshooting tips, and frequently asked questions.
        </p>
      </div>

      {/* Owner Direct Contact Card */}
      <section className="rounded-3xl border border-indigo-200 bg-gradient-to-br from-indigo-600 to-violet-700 p-6 text-white shadow-lg sm:p-8">
        <div className="flex flex-wrap items-start justify-between gap-6">
          <div className="space-y-3">
            <div className="inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1 text-xs font-semibold">
              <Sparkles size={14} />
              Platform Owner & Direct Support
            </div>
            <h3 className="text-2xl font-bold">Need help or custom AI solutions?</h3>
            <p className="max-w-xl text-sm leading-6 text-indigo-100">
              Reach out directly to the founder and owner of InsightForge AI for support,
              feedback, enterprise collaborations, or custom business analytics deployments.
            </p>
          </div>

          <div className="w-full max-w-md space-y-3 rounded-2xl bg-white/10 p-5 backdrop-blur">
            <div className="flex items-center gap-3">
              <div className="rounded-xl bg-white/20 p-2.5">
                <User size={20} />
              </div>
              <div>
                <p className="text-xs text-indigo-200">Platform Owner</p>
                <p className="font-bold">Tejas Gaikwad (Founder, InsightForge AI)</p>
              </div>
            </div>

            <a
              href="mailto:tejgaikwad45@gmail.com"
              className="flex items-center gap-3 rounded-xl bg-white/10 p-3 transition hover:bg-white/20"
            >
              <Mail size={19} className="shrink-0 text-amber-300" />
              <div>
                <p className="text-xs text-indigo-200">Support Email</p>
                <p className="font-semibold">tejgaikwad45@gmail.com</p>
              </div>
            </a>

            <a
              href="tel:+918623086119"
              className="flex items-center gap-3 rounded-xl bg-white/10 p-3 transition hover:bg-white/20"
            >
              <Phone size={19} className="shrink-0 text-emerald-300" />
              <div>
                <p className="text-xs text-indigo-200">Mobile / WhatsApp</p>
                <p className="font-semibold">+91 8623086119</p>
              </div>
            </a>
          </div>
        </div>
      </section>

      {/* Quick Best Practices */}
      <section className="grid gap-4 md:grid-cols-3">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <CheckCircle2 className="text-emerald-600" size={22} />
          <h4 className="mt-3 font-bold text-slate-900 dark:text-white">1. Clean Before Modeling</h4>
          <p className="mt-1.5 text-sm text-slate-500 dark:text-slate-400">
            Run the Data Cleaning Studio after uploading so missing values, dirty strings, and extreme outliers are handled automatically.
          </p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <MessageSquare className="text-indigo-600" size={22} />
          <h4 className="mt-3 font-bold text-slate-900 dark:text-white">2. Ask Dataset-Specific Questions</h4>
          <p className="mt-1.5 text-sm text-slate-500 dark:text-slate-400">
            In AI Analyst, reference your columns or metrics directly for crisp, dataset-grounded answers with or without Groq AI.
          </p>
        </div>
        <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <ShieldCheck className="text-violet-600" size={22} />
          <h4 className="mt-3 font-bold text-slate-900 dark:text-white">3. Export Executive Reports</h4>
          <p className="mt-1.5 text-sm text-slate-500 dark:text-slate-400">
            Download combined PDF executive briefings, multi-sheet Excel workbooks, or cleaned CSV exports anytime.
          </p>
        </div>
      </section>

      {/* FAQs */}
      <section className="rounded-2xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
        <div className="mb-4 flex items-center gap-2">
          <HelpCircle size={20} className="text-indigo-600" />
          <h3 className="font-bold text-slate-900 dark:text-white">
            Frequently Asked Questions
          </h3>
        </div>
        <div className="space-y-4">
          {faqs.map((item) => (
            <div
              key={item.q}
              className="rounded-xl border border-slate-100 bg-slate-50 p-4 dark:border-slate-800 dark:bg-slate-800/50"
            >
              <p className="font-semibold text-slate-900 dark:text-white">{item.q}</p>
              <p className="mt-1.5 text-sm leading-6 text-slate-600 dark:text-slate-300">{item.a}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

export default Support;
