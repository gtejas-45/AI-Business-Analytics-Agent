import { BarChart3, LineChart, PieChart } from "lucide-react";

function Visualizations() {
  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold">Business Visualizations</h2>
        <p className="mt-2 text-sm text-slate-500">
          Explore trends, distributions, and relationships in your data.
        </p>
      </div>

      <div className="grid gap-5 md:grid-cols-3">
        {[
          {
            title: "Bar Charts",
            description: "Compare categories and business metrics.",
            icon: BarChart3,
          },
          {
            title: "Trend Analysis",
            description: "Understand changes over time.",
            icon: LineChart,
          },
          {
            title: "Distribution",
            description: "Understand proportions and distributions.",
            icon: PieChart,
          },
        ].map((item) => {
          const Icon = item.icon;

          return (
            <div
              key={item.title}
              className="rounded-2xl border border-slate-200 bg-white p-6"
            >
              <div className="w-fit rounded-xl bg-indigo-50 p-3 text-indigo-600">
                <Icon size={25} />
              </div>
              <h3 className="mt-5 font-bold">{item.title}</h3>
              <p className="mt-2 text-sm text-slate-500">
                {item.description}
              </p>
            </div>
          );
        })}
      </div>

      <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-12 text-center">
        <BarChart3 className="mx-auto text-slate-300" size={40} />
        <h3 className="mt-4 font-semibold">No visualizations generated</h3>
        <p className="mt-2 text-sm text-slate-500">
          Generated charts will appear here after dataset analysis.
        </p>
        <p className="mt-3 text-xs text-slate-400">
          Visualization agent integration will be added in Module 14.10.
        </p>
      </div>
    </div>
  );
}

export default Visualizations;