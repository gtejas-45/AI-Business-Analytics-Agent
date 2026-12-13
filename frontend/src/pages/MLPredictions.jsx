import { BrainCircuit, Target, TrendingUp } from "lucide-react";

function MLPredictions() {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Machine Learning Predictions</h2>
        <p className="mt-2 text-sm text-slate-500">
          Build predictive models using your business datasets.
        </p>
      </div>

      <div className="grid gap-5 md:grid-cols-3">
        <PredictionCard
          icon={TrendingUp}
          title="Regression"
          description="Predict continuous numerical values."
        />

        <PredictionCard
          icon={Target}
          title="Classification"
          description="Predict categories and classes."
        />

        <PredictionCard
          icon={BrainCircuit}
          title="Model Evaluation"
          description="Evaluate model performance and metrics."
        />
      </div>

      <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center">
        <BrainCircuit className="mx-auto text-slate-300" size={40} />
        <h3 className="mt-4 font-semibold">No prediction jobs yet</h3>
        <p className="mt-2 text-sm text-slate-500">
          Your trained models and prediction results will appear here.
        </p>
        <p className="mt-3 text-xs text-slate-400">
          ML prediction interface will be connected in Module 14.11.
        </p>
      </div>
    </div>
  );
}

function PredictionCard({ icon: Icon, title, description }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-6">
      <div className="w-fit rounded-xl bg-indigo-50 p-3 text-indigo-600">
        <Icon size={25} />
      </div>
      <h3 className="mt-5 font-bold">{title}</h3>
      <p className="mt-2 text-sm text-slate-500">{description}</p>
    </div>
  );
}

export default MLPredictions;