import { Link } from "react-router-dom";
import { ArrowUpRight } from "lucide-react";
import { PriorityBadge, StatusBadge } from "./Badge.jsx";
import { EmptyState } from "./Feedback.jsx";
import { timeAgo } from "../utils/format.js";

export default function RecentTickets({ tickets = [], title = "Recent tickets", linkTo = "/tickets" }) {
  return (
    <div className="card overflow-hidden">
      <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
        <h3 className="text-sm font-bold text-slate-800">{title}</h3>
        <Link to={linkTo} className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:text-brand-700">
          View all <ArrowUpRight size={14} />
        </Link>
      </div>
      {tickets.length === 0 ? (
        <EmptyState title="No tickets yet" message="New activity will appear here." />
      ) : (
        <ul className="divide-y divide-slate-100">
          {tickets.map((ticket) => (
            <li key={ticket.ticket_id}>
              <Link
                to={`/tickets/${ticket.ticket_id}`}
                className="flex flex-col gap-2 px-5 py-3.5 transition hover:bg-slate-50 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-[11px] font-semibold text-brand-600">{ticket.ticket_id}</span>
                    <span className="text-[11px] text-slate-400">{timeAgo(ticket.created_at)}</span>
                  </div>
                  <p className="mt-0.5 truncate text-sm font-semibold text-slate-800">{ticket.title}</p>
                  {ticket.created_by && (
                    <p className="text-xs text-slate-400">Raised by {ticket.created_by}</p>
                  )}
                </div>
                <div className="flex shrink-0 items-center gap-2">
                  <PriorityBadge priority={ticket.priority} />
                  <StatusBadge status={ticket.status} />
                </div>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
