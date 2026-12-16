import { Link } from "react-router-dom";
import { ChevronRight } from "lucide-react";
import { PriorityBadge, StatusBadge } from "./Badge.jsx";
import Avatar from "./Avatar.jsx";
import { EmptyState } from "./Feedback.jsx";
import { formatDate } from "../utils/format.js";

export default function TicketTable({ tickets = [], showCreator = false, showAssignee = true, emptyTitle, emptyMessage }) {
  if (!tickets.length) {
    return <EmptyState title={emptyTitle || "No tickets found"} message={emptyMessage || "Tickets matching your filters will appear here."} />;
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[760px] border-collapse">
        <thead className="table-head">
          <tr>
            <th className="px-4 py-3 font-semibold">Ticket</th>
            <th className="px-4 py-3 font-semibold">Priority</th>
            <th className="px-4 py-3 font-semibold">Status</th>
            {showCreator && <th className="px-4 py-3 font-semibold">Created by</th>}
            {showAssignee && <th className="px-4 py-3 font-semibold">Assignee</th>}
            <th className="px-4 py-3 font-semibold">Updated</th>
            <th className="px-4 py-3" />
          </tr>
        </thead>
        <tbody>
          {tickets.map((ticket) => (
            <tr key={ticket.ticket_id} className="group transition hover:bg-slate-50/80">
              <td className="table-cell">
                <Link to={`/tickets/${ticket.ticket_id}`} className="block">
                  <span className="font-mono text-xs font-semibold text-brand-600">{ticket.ticket_id}</span>
                  <span className="mt-0.5 block max-w-xs truncate font-semibold text-slate-800 group-hover:text-brand-700">
                    {ticket.title}
                  </span>
                  <span className="mt-0.5 block text-xs capitalize text-slate-400">
                    {ticket.category_display || ticket.category}
                  </span>
                </Link>
              </td>
              <td className="table-cell">
                <PriorityBadge priority={ticket.priority} />
              </td>
              <td className="table-cell">
                <StatusBadge status={ticket.status} />
              </td>
              {showCreator && (
                <td className="table-cell">
                  <div className="flex items-center gap-2">
                    <Avatar size="sm" name={ticket.created_by_detail?.full_name || ticket.created_by_detail?.email} />
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-slate-700">
                        {ticket.created_by_detail?.full_name || "—"}
                      </p>
                      <p className="truncate text-xs text-slate-400">{ticket.created_by_detail?.email}</p>
                    </div>
                  </div>
                </td>
              )}
              {showAssignee && (
                <td className="table-cell">
                  {ticket.assigned_to_detail ? (
                    <div className="flex items-center gap-2">
                      <Avatar size="sm" name={ticket.assigned_to_detail.full_name} />
                      <span className="text-sm text-slate-700">{ticket.assigned_to_detail.full_name}</span>
                    </div>
                  ) : (
                    <span className="text-sm italic text-slate-400">Unassigned</span>
                  )}
                </td>
              )}
              <td className="table-cell whitespace-nowrap text-slate-500">{formatDate(ticket.updated_at, false)}</td>
              <td className="table-cell text-right">
                <Link
                  to={`/tickets/${ticket.ticket_id}`}
                  className="inline-flex items-center gap-0.5 text-xs font-semibold text-brand-600 hover:text-brand-700"
                >
                  View <ChevronRight size={14} />
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
