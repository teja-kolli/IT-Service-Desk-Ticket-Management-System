import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowUpRight, BriefcaseBusiness, CheckCircle2, Clock3, Users } from "lucide-react";
import PageHeader from "../../components/PageHeader.jsx";
import Avatar from "../../components/Avatar.jsx";
import { ErrorState, Spinner } from "../../components/Feedback.jsx";
import { useToast } from "../../context/ToastContext.jsx";
import { apiError } from "../../services/api.js";
import { fetchAgents } from "../../services/admin.js";
import { fetchTickets } from "../../services/tickets.js";
import { StatusBadge, PriorityBadge } from "../../components/Badge.jsx";
import { formatDate } from "../../utils/format.js";

export default function AgentManagementPage() {
  const [agents, setAgents] = useState([]);
  const [activeTickets, setActiveTickets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const toast = useToast();

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const [agentData, ticketData] = await Promise.all([
        fetchAgents(),
        fetchTickets({ page_size: 100, ordering: "-updated_at" }),
      ]);
      setAgents(agentData || []);
      setActiveTickets((ticketData.results || []).filter((ticket) => ticket.assigned_to));
    } catch (err) {
      setError(apiError(err, "Unable to load agents."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const workload = useMemo(
    () =>
      agents.map((agent) => {
        const tickets = activeTickets.filter((ticket) => ticket.assigned_to === agent.id);
        return {
          ...agent,
          active: tickets.filter((ticket) => ["assigned", "in_progress", "pending"].includes(ticket.status)).length,
          resolved: tickets.filter((ticket) => ["resolved", "closed"].includes(ticket.status)).length,
          tickets,
        };
      }),
    [agents, activeTickets]
  );

  if (loading) return <Spinner label="Loading agents…" />;
  if (error) return <ErrorState message={error} onRetry={load} />;

  return (
    <div>
      <PageHeader
        title="Agent management"
        subtitle="Monitor support agent workload and jump into their active assignments."
        actions={
          <Link to="/admin/users" className="btn-primary">
            <Users size={16} /> Manage accounts
          </Link>
        }
      />

      {workload.length === 0 ? (
        <div className="card p-10 text-center">
          <p className="font-semibold text-slate-700">No agents yet</p>
          <p className="mt-1 text-sm text-slate-500">
            Create an IT Support Agent account from User Management to get started.
          </p>
          <Link to="/admin/users" className="btn-primary mt-4 inline-flex">
            Add an agent
          </Link>
        </div>
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {workload.map((agent) => (
              <div key={agent.id} className="card p-5">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <Avatar name={agent.full_name || agent.email} />
                    <div className="min-w-0">
                      <p className="truncate font-bold text-slate-800">{agent.full_name || agent.email}</p>
                      <p className="truncate text-xs text-slate-400">{agent.email}</p>
                    </div>
                  </div>
                  <span className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2 py-1 text-[10px] font-bold uppercase text-indigo-700">
                    {agent.role}
                  </span>
                </div>
                <div className="mt-4 grid grid-cols-3 gap-2 rounded-xl bg-slate-50 p-3 text-center">
                  <div>
                    <p className="text-lg font-bold text-amber-600">{agent.active}</p>
                    <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-400">Active</p>
                  </div>
                  <div>
                    <p className="text-lg font-bold text-emerald-600">{agent.resolved}</p>
                    <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-400">Resolved</p>
                  </div>
                  <div>
                    <p className="text-lg font-bold text-slate-700">{agent.tickets.length}</p>
                    <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-400">Total</p>
                  </div>
                </div>
                {agent.tickets.length > 0 ? (
                  <div className="mt-4 space-y-2">
                    {agent.tickets.slice(0, 2).map((ticket) => (
                      <Link
                        key={ticket.ticket_id}
                        to={`/tickets/${ticket.ticket_id}`}
                        className="block rounded-lg border border-slate-100 px-3 py-2 transition hover:border-brand-200 hover:bg-brand-50/40"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-mono text-[10px] font-bold text-brand-600">{ticket.ticket_id}</span>
                          <StatusBadge status={ticket.status} />
                        </div>
                        <p className="mt-0.5 truncate text-xs font-medium text-slate-700">{ticket.title}</p>
                      </Link>
                    ))}
                  </div>
                ) : (
                  <p className="mt-4 text-center text-xs italic text-slate-400">No assigned tickets</p>
                )}
              </div>
            ))}
          </div>

          <div className="card mt-6 overflow-hidden">
            <div className="border-b border-slate-100 px-5 py-4">
              <h3 className="text-sm font-bold text-slate-800">Recently assigned tickets</h3>
              <p className="text-xs text-slate-500">Latest tickets across all support agents</p>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[700px]">
                <thead className="table-head">
                  <tr>
                    <th className="px-4 py-3 font-semibold">Ticket</th>
                    <th className="px-4 py-3 font-semibold">Assignee</th>
                    <th className="px-4 py-3 font-semibold">Priority</th>
                    <th className="px-4 py-3 font-semibold">Status</th>
                    <th className="px-4 py-3 font-semibold">Updated</th>
                  </tr>
                </thead>
                <tbody>
                  {activeTickets.slice(0, 8).map((ticket) => (
                    <tr key={ticket.ticket_id} className="hover:bg-slate-50/70">
                      <td className="table-cell">
                        <Link to={`/tickets/${ticket.ticket_id}`} className="group">
                          <span className="font-mono text-[11px] font-bold text-brand-600">{ticket.ticket_id}</span>
                          <span className="block max-w-xs truncate text-sm font-semibold text-slate-800 group-hover:text-brand-700">
                            {ticket.title}
                          </span>
                        </Link>
                      </td>
                      <td className="table-cell text-slate-600">
                        {ticket.assigned_to_detail?.full_name || "—"}
                      </td>
                      <td className="table-cell"><PriorityBadge priority={ticket.priority} /></td>
                      <td className="table-cell"><StatusBadge status={ticket.status} /></td>
                      <td className="table-cell whitespace-nowrap text-slate-500">{formatDate(ticket.updated_at, false)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
