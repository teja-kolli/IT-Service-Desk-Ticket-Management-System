import { AlertCircle, Inbox, Loader2, RefreshCw } from "lucide-react";

export function Spinner({ label = "Loading…", className = "" }) {
  return (
    <div className={`flex items-center justify-center gap-2 py-12 text-sm text-slate-500 ${className}`}>
      <Loader2 size={18} className="animate-spin" />
      {label}
    </div>
  );
}

export function ErrorState({ message, onRetry }) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 rounded-2xl border border-rose-100 bg-rose-50/50 px-6 py-10 text-center">
      <AlertCircle className="text-rose-500" size={28} />
      <div>
        <p className="font-semibold text-rose-800">Could not load data</p>
        <p className="mt-1 text-sm text-rose-600">{message}</p>
      </div>
      {onRetry && (
        <button className="btn-secondary" onClick={onRetry}>
          <RefreshCw size={15} /> Try again
        </button>
      )}
    </div>
  );
}

export function EmptyState({ title, message, action, icon: Icon = Inbox }) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 px-6 py-14 text-center">
      <div className="rounded-2xl bg-slate-100 p-3 text-slate-400">
        <Icon size={26} />
      </div>
      <div>
        <p className="font-semibold text-slate-800">{title}</p>
        {message && <p className="mt-1 max-w-sm text-sm text-slate-500">{message}</p>}
      </div>
      {action}
    </div>
  );
}

export function SkeletonRows({ rows = 5, cols = 5 }) {
  return (
    <div className="divide-y divide-slate-100">
      {Array.from({ length: rows }).map((_, rowIndex) => (
        <div key={rowIndex} className="flex items-center gap-4 px-4 py-4">
          {Array.from({ length: cols }).map((_, colIndex) => (
            <div
              key={colIndex}
              className="skeleton h-4"
              style={{ width: `${[22, 30, 16, 14, 10][colIndex % 5]}%` }}
            />
          ))}
        </div>
      ))}
    </div>
  );
}
