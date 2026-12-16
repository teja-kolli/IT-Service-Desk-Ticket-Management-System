import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { PlusCircle, RotateCcw, SlidersHorizontal } from "lucide-react";
import { useAuth } from "../context/AuthContext.jsx";
import { useDebounce } from "../hooks/useDebounce.js";
import { fetchTickets, CATEGORIES, PRIORITIES, STATUSES } from "../services/tickets.js";
import TicketTable from "../components/TicketTable.jsx";
import Pagination from "../components/Pagination.jsx";
import SearchInput from "../components/SearchInput.jsx";
import Select from "../components/Select.jsx";
import PageHeader from "../components/PageHeader.jsx";
import { ErrorState, SkeletonRows } from "../components/Feedback.jsx";
import { apiError } from "../services/api.js";

const PAGE_SIZE = 10;

export default function TicketsPage({ adminView = false }) {
  const { isEmployee, isAdmin } = useAuth();
  const [tickets, setTickets] = useState([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [priority, setPriority] = useState("");
  const [category, setCategory] = useState("");
  const [ordering, setOrdering] = useState("-created_at");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [reloadKey, setReloadKey] = useState(0);
  const debouncedSearch = useDebounce(search);

  const params = useMemo(
    () => ({
      page,
      page_size: PAGE_SIZE,
      ...(debouncedSearch ? { search: debouncedSearch } : {}),
      ...(status ? { status } : {}),
      ...(priority ? { priority } : {}),
      ...(category ? { category } : {}),
      ordering,
    }),
    [page, debouncedSearch, status, priority, category, ordering]
  );

  useEffect(() => {
    setPage(1);
  }, [debouncedSearch, status, priority, category, ordering]);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    fetchTickets(params)
      .then((data) => {
        if (!active) return;
        setTickets(data.results || []);
        setCount(data.count ?? data.results?.length ?? 0);
      })
      .catch((err) => active && setError(apiError(err, "Unable to load tickets.")))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [params, reloadKey]);

  const resetFilters = () => {
    setSearch("");
    setStatus("");
    setPriority("");
    setCategory("");
    setOrdering("-created_at");
  };

  const showCreator = adminView || !isEmployee;
  const hasFilters = search || status || priority || category;

  return (
    <div>
      <PageHeader
        title={adminView ? "All tickets" : isEmployee ? "My tickets" : isAdmin ? "All tickets" : "Assigned tickets"}
        subtitle={
          adminView
            ? "Search, filter, and manage every ticket in the organization."
            : isEmployee
            ? "Track the status and progress of every request you have raised."
            : "Work through your support queue and keep requesters updated."
        }
        actions={
          isEmployee && (
            <Link to="/tickets/create" className="btn-primary">
              <PlusCircle size={16} /> New ticket
            </Link>
          )
        }
      />

      <div className="card overflow-hidden">
        <div className="border-b border-slate-100 p-4">
          <div className="flex flex-col gap-3 lg:flex-row lg:items-center">
            <SearchInput
              value={search}
              onChange={setSearch}
              placeholder="Search by ticket ID or title…"
              className="lg:max-w-xs"
            />
            <div className="grid flex-1 grid-cols-2 gap-2 sm:grid-cols-4">
              <Select value={status} onChange={setStatus} placeholder="All statuses" options={STATUSES} />
              <Select value={priority} onChange={setPriority} placeholder="All priorities" options={PRIORITIES} />
              <Select value={category} onChange={setCategory} placeholder="All categories" options={CATEGORIES} />
              <Select
                value={ordering}
                onChange={setOrdering}
                options={[
                  { value: "-created_at", label: "Newest first" },
                  { value: "created_at", label: "Oldest first" },
                  { value: "priority", label: "Priority" },
                  { value: "-updated_at", label: "Recently updated" },
                ]}
              />
            </div>
            {hasFilters && (
              <button className="btn-secondary shrink-0" onClick={resetFilters}>
                <RotateCcw size={15} /> Reset
              </button>
            )}
          </div>
          {hasFilters && (
            <p className="mt-2 flex items-center gap-1.5 text-xs text-slate-400">
              <SlidersHorizontal size={13} /> Filters applied · {count} ticket{count === 1 ? "" : "s"} found
            </p>
          )}
        </div>

        {error ? (
          <div className="p-4">
            <ErrorState message={error} onRetry={() => setReloadKey((current) => current + 1)} />
          </div>
        ) : loading ? (
          <SkeletonRows rows={6} cols={5} />
        ) : (
          <>
            <TicketTable
              tickets={tickets}
              showCreator={showCreator}
              showAssignee
              emptyTitle={hasFilters ? "No matching tickets" : "No tickets yet"}
              emptyMessage={
                hasFilters
                  ? "Try adjusting or clearing your filters."
                  : isEmployee
                  ? "Create your first support ticket to get started."
                  : "New tickets will show up here as they arrive."
              }
            />
            <Pagination
              page={page}
              pageSize={PAGE_SIZE}
              count={count}
              onPageChange={setPage}
            />
          </>
        )}
      </div>
    </div>
  );
}
