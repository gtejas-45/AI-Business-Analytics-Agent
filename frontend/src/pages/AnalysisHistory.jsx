import { Clock3, FileText } from "lucide-react";

function AnalysisHistory() {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Analysis History</h2>
        <p className="mt-2 text-sm text-slate-500">
          Review previous analyses, reports, and generated insights.
        </p>
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white p-12 text-center">
        <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-600">
          <Clock3 size={32} />
        </div>

        <h3 className="mt-5 font-bold">No analysis history available</h3>

        <p className="mt-2 text-sm text-slate-500">
          Your completed analysis records and reports will appear here.
        </p>

        <p className="mt-3 text-xs text-slate-400">
          History and report integration will be implemented in Module 14.13.
        </p>

        <FileText className="mx-auto mt-6 text-slate-300" size={24} />
      </div>
    </div>
  );
}

export default AnalysisHistory;