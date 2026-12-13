import { Database, FileSpreadsheet, Plus, Trash2 } from "lucide-react";

function Datasets({ datasets, onUploadClick, onDelete }) {
  return (
    <div className="space-y-6">
      <section className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-2xl font-bold">Dataset Management</h2>
          <p className="mt-2 text-sm text-slate-500">
            View and manage your selected business datasets.
          </p>
        </div>

        <button
          type="button"
          onClick={onUploadClick}
          className="flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-semibold text-white hover:bg-indigo-700"
        >
          <Plus size={18} />
          Add Dataset
        </button>
      </section>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <div className="rounded-2xl border border-slate-200 bg-white p-5">
          <Database className="text-indigo-600" size={24} />
          <p className="mt-4 text-sm text-slate-500">Selected datasets</p>
          <h3 className="mt-1 text-3xl font-bold">{datasets.length}</h3>
        </div>
      </div>

      <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white">
        <div className="border-b border-slate-200 p-5">
          <h3 className="font-bold">Your Datasets</h3>
          <p className="mt-1 text-sm text-slate-500">
            Files selected during this browser session.
          </p>
        </div>

        {datasets.length === 0 ? (
          <div className="px-5 py-16 text-center">
            <Database className="mx-auto text-slate-300" size={38} />
            <h3 className="mt-4 font-semibold">No datasets yet</h3>
            <p className="mt-2 text-sm text-slate-500">
              Upload a CSV or Excel file to get started.
            </p>
            <button
              type="button"
              onClick={onUploadClick}
              className="mt-5 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-semibold text-white hover:bg-indigo-700"
            >
              Upload Dataset
            </button>
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {datasets.map((dataset) => (
              <div
                key={dataset.id}
                className="flex items-center justify-between gap-4 p-5"
              >
                <div className="flex min-w-0 items-center gap-3">
                  <div className="rounded-xl bg-indigo-50 p-3 text-indigo-600">
                    <FileSpreadsheet size={22} />
                  </div>

                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold">
                      {dataset.name}
                    </p>
                    <p className="mt-1 text-xs text-slate-500">
                      {dataset.size} · {dataset.type} · Selected locally
                    </p>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={() => onDelete(dataset.id)}
                  title="Remove dataset"
                  className="rounded-lg p-2 text-red-500 hover:bg-red-50"
                >
                  <Trash2 size={19} />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      <p className="text-xs text-slate-500">
        Note: These files are currently stored only in frontend memory.
        Backend upload and database storage will be implemented next.
      </p>
    </div>
  );
}

export default Datasets;