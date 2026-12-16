import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { History } from "lucide-react";
import PageHeader from "../../components/PageHeader.jsx";
import SearchInput from "../../components/SearchInput.jsx";
import Select from "../../components/Select.jsx";
import Avatar from "../../components/Avatar.jsx";
import Pagination from "../../components/Pagination.jsx";
import { EmptyState, ErrorState, SkeletonRows } from "../../components/Feedback.jsx";
import { useDebounce } from "../../hooks/useDebounce.js";
import { fetchAuditLog } from "../../services/admin.js";
import { apiError } from "../../services/api.js";
import { formatDate } from "../../utils/format.js";

const actionOptions = [
  { value: "created", label: "Ticket created" },
  { value: "status_changed", label: "Status changed" },
  { value: "priority_changed", label: "Priority changed" },
  { value: "assigned", label: "Agent assigned" },
  { value: "unassigned", label: "Agent unassigned" },
  { value: "resolved", label: "Ticket resolved" },
  { value: "closed", label: "Ticket closed" },
  { value: "reopened", label: "Ticket reopened" },
  { value: "commented", label: "Comment added" },
];

const PAGE_SIZE = 15;

export default function AuditHistoryPage() {
  const [entries, setEntries] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [action, setAction] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [reloadKey, setReloadKey] = useState(0);
  const debouncedSearch = useDebounce(search);

  useEffect(() => {
    setPage(1);
  }, [debouncedSearch, action]);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    fetchAuditLog({
      page,
      page_size: PAGE_SIZE,
      ...(debouncedSearch ? { search: debouncedSearch } : {}),
      ...(action ? { action } : {}),
    })
      .then((data) => {
        if (!active) return;
        setEntries(data.results || []);
        setCount(data.count || 0);
      })
      .catch((err) => active && setError(apiError(err, "Unable to load audit history.")))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [page, debouncedSearch, action, reloadKey]);

  return (
    <div>
      <PageHeader
        title="Audit history"
        subtitle="A complete trail of every significant action taken on tickets."
      />

      <div className="card overflow-hidden">
        <div className="flex flex-col gap-3 border-b border-slate-100 p-4 sm:flex-row sm:items-center">
          <SearchInput value={search} onChange={setSearch} placeholder="Search ticket or user…" className="sm:max-w-xs" />
          <Select value={action} onChange={setAction} placeholder="All actions" options={actionOptions} className="sm:max-w-[220px]" />
        </div>

        {error ? (
          <div className="p-4"><ErrorState message={error} onRetry={() => setReloadKey((current) => current + 1)} /></div>
        ) : loading ? (
          <SkeletonRows rows={8} cols={4} />
        ) : entries.length === 0 ? (
          <EmptyState title="No audit entries" message="Important ticket actions will be recorded here." icon={History} />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[820px]">
                <thead className="table-head">
                  <tr>
                    <th className="px-4 py-3 font-semibold">Action</th>
                    <th className="px-4 py-3 font-semibold">Ticket</th>
                    <th className="px-4 py-3 font-semibold">Performed by</th>
                    <th className="px-4 py-3 font-semibold">Details</th>
                    <th className="px-4 py-3 font-semibold">When</th>
                  </tr>
                </thead>
                <tbody>
                  {entries.map((entry) => (
                    <tr key={entry.id} className="hover:bg-slate-50/70">
                      <td className="table-cell">
                        <span className="inline-flex rounded-full bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700">
                          {entry.action_display}
                        </span>
                      </td>
                      <td className="table-cell">
                        <Link to={`/tickets/${entry.ticket_id}`} className="font-mono text-xs font-bold text-brand-600 hover:text-brand-700">
                          {entry.ticket_id}
                        </Link>
                        <p className="max-w-[220px] truncate text-xs text-slate-500">{entry.ticket_title}</p>
                      </td>
                      <td className="table-cell">
                        <div className="flex items-center gap-2">
                          <Avatar size="sm" name={entry.performed_by?.full_name || entry.performed_by?.email} />
                          <div className="min-w-0">
                            <p className="truncate text-sm font-medium text-slate-700">{entry.performed_by?.full_name || "—"}</p>
                            <p className="truncate text-[11px] capitalize text-slate-400">{entry.performed_by?.role}</p>
                          </div>
                        </div>
                      </td>
                      <td className="table-cell">
                        <p className="max-w-[260px] truncate text-sm text-slate-600">{entry.description || "—"}</p>
                        {(entry.old_value || entry.new_value) && (
                          <p className="text-[11px] text-slate-400">
                            {entry.old_value || "—"} → {entry.new_value || "—"}
                          </p>
                        )}
                      </td>
                      <td className="table-cell whitespace-nowrap text-slate-500">{formatDate(entry.created_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination page={page} pageSize={PAGE_SIZE} count={count} onPageChange={setPage} />
          </>
        )}
      </div>
    </div>
  );
}
