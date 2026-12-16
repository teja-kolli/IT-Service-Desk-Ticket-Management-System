import { ChevronLeft, ChevronRight } from "lucide-react";

export default function Pagination({ page, pageSize, count, onPageChange }) {
  const totalPages = Math.max(1, Math.ceil(count / Math.max(pageSize, 1)));
  if (count === 0) return null;
  const start = (page - 1) * pageSize + 1;
  const end = Math.min(page * pageSize, count);

  return (
    <div className="flex flex-col items-center justify-between gap-3 border-t border-slate-100 px-4 py-3 text-sm text-slate-500 sm:flex-row">
      <span>
        Showing <strong className="font-semibold text-slate-700">{start}</strong>–
        <strong className="font-semibold text-slate-700">{end}</strong> of{" "}
        <strong className="font-semibold text-slate-700">{count}</strong>
      </span>
      <div className="flex items-center gap-1">
        <button
          className="btn-secondary !px-2.5 !py-1.5"
          disabled={page <= 1}
          onClick={() => onPageChange(page - 1)}
          aria-label="Previous page"
        >
          <ChevronLeft size={16} />
        </button>
        <span className="px-3 text-xs font-semibold text-slate-600">
          Page {page} of {totalPages}
        </span>
        <button
          className="btn-secondary !px-2.5 !py-1.5"
          disabled={page >= totalPages}
          onClick={() => onPageChange(page + 1)}
          aria-label="Next page"
        >
          <ChevronRight size={16} />
        </button>
      </div>
    </div>
  );
}
