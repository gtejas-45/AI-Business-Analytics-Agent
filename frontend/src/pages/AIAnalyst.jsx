import { Bot, MessageSquare, Sparkles } from "lucide-react";

function AIAnalyst() {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">AI Business Analyst</h2>
        <p className="mt-2 text-sm text-slate-500">
          Ask questions about your business data using natural language.
        </p>
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white p-8">
        <div className="mx-auto max-w-xl py-10 text-center">
          <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-indigo-100 text-indigo-600">
            <Bot size={32} />
          </div>

          <h3 className="mt-5 text-xl font-bold">
            Your AI Analyst is ready for integration
          </h3>

          <p className="mt-3 text-sm leading-6 text-slate-500">
            Soon you will be able to ask questions, analyze KPIs, identify
            business risks, investigate root causes, and receive
            recommendations from your multi-agent system.
          </p>

          <div className="mt-6 flex flex-wrap justify-center gap-2">
            <span className="rounded-full bg-indigo-50 px-3 py-2 text-xs text-indigo-700">
              <Sparkles className="mr-1 inline" size={13} />
              Business insights
            </span>
            <span className="rounded-full bg-violet-50 px-3 py-2 text-xs text-violet-700">
              <MessageSquare className="mr-1 inline" size={13} />
              Natural language
            </span>
          </div>

          <div className="mt-8 rounded-xl bg-slate-50 p-4 text-sm text-slate-500">
            Backend agent integration is coming in Module 14.8.
          </div>
        </div>
      </div>
    </div>
  );
}

export default AIAnalyst;