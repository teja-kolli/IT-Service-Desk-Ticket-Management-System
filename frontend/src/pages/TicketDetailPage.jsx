import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft,
  CalendarDays,
  CheckCircle2,
  Clock3,
  FileText,
  Loader2,
  Lock,
  MessageSquare,
  Send,
  ShieldCheck,
  Tag,
  User,
  UserCog,
} from "lucide-react";
import { useAuth } from "../context/AuthContext.jsx";
import { useToast } from "../context/ToastContext.jsx";
import { apiError } from "../services/api.js";
import {
  acceptTicket,
  addComment,
  assignTicket,
  closeTicket,
  fetchComments,
  fetchHistory,
  fetchTicket,
  PRIORITIES,
  reopenTicket,
  resolveTicket,
  STATUS_TRANSITIONS,
  updateTicket,
} from "../services/tickets.js";
import { fetchAgents } from "../services/admin.js";
import Avatar from "../components/Avatar.jsx";
import { PriorityBadge, StatusBadge } from "../components/Badge.jsx";
import Select from "../components/Select.jsx";
import Modal from "../components/Modal.jsx";
import ConfirmDialog from "../components/ConfirmDialog.jsx";
import { ErrorState, Spinner } from "../components/Feedback.jsx";
import { formatDate, humanize, timeAgo } from "../utils/format.js";

const tabs = [
  { id: "conversation", label: "Conversation", icon: MessageSquare },
  { id: "history", label: "History", icon: Clock3 },
  { id: "details", label: "Details", icon: FileText },
];

export default function TicketDetailPage() {
  const { ticketId } = useParams();
  const { user, isAdmin, isAgent } = useAuth();
  const toast = useToast();

  const [ticket, setTicket] = useState(null);
  const [comments, setComments] = useState([]);
  const [history, setHistory] = useState([]);
  const [agents, setAgents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [tab, setTab] = useState("conversation");
  const [busy, setBusy] = useState(false);

  const [comment, setComment] = useState("");
  const [internal, setInternal] = useState(false);
  const [resolutionOpen, setResolutionOpen] = useState(false);
  const [resolutionNotes, setResolutionNotes] = useState("");
  const [reopenOpen, setReopenOpen] = useState(false);
  const [reopenReason, setReopenReason] = useState("");
  const [closeConfirm, setCloseConfirm] = useState(false);
  const [assignOpen, setAssignOpen] = useState(false);
  const [selectedAgent, setSelectedAgent] = useState("");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      const ticketData = await fetchTicket(ticketId);
      setTicket(ticketData);
      const [commentData, historyData] = await Promise.all([
        fetchComments(ticketId).catch(() => []),
        fetchHistory(ticketId).catch(() => []),
      ]);
      setComments(Array.isArray(commentData) ? commentData : []);
      setHistory(Array.isArray(historyData) ? historyData : []);
    } catch (err) {
      setError(apiError(err, "Unable to load this ticket."));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ticketId]);

  useEffect(() => {
    if (isAdmin) fetchAgents().then(setAgents).catch(() => setAgents([]));
  }, [isAdmin]);

  const canManage = isAdmin || (isAgent && ticket?.assigned_to === user?.id);
  const statusOptions = useMemo(
    () =>
      (STATUS_TRANSITIONS[ticket?.status] || [])
        .filter((value) => value !== "resolved" && value !== "closed" && value !== "open")
        .map((value) => ({ value, label: humanize(value) })),
    [ticket?.status]
  );

  const run = async (action, successMessage) => {
    setBusy(true);
    try {
      await action();
      toast.success(successMessage);
      await load();
      return true;
    } catch (err) {
      toast.error(apiError(err));
      return false;
    } finally {
      setBusy(false);
    }
  };

  const submitComment = async (event) => {
    event.preventDefault();
    if (!comment.trim()) return;
    setBusy(true);
    try {
      const created = await addComment(ticketId, { body: comment.trim(), is_internal: internal });
      setComments((current) => [...current, created]);
      setComment("");
      setInternal(false);
      toast.success("Comment added.");
    } catch (err) {
      toast.error(apiError(err, "Unable to add comment."));
    } finally {
      setBusy(false);
    }
  };

  if (loading) return <Spinner label="Loading ticket…" />;
  if (error) return <ErrorState message={error} onRetry={load} />;
  if (!ticket) return null;

  const isCreator = ticket.created_by === user?.id;
  const canReopen = isCreator && ["resolved", "closed"].includes(ticket.status);
  const canAccept = isAgent && !ticket.assigned_to && ticket.status !== "closed";
  const canResolve = canManage && ["assigned", "in_progress", "pending"].includes(ticket.status);
  const canClose = canManage && ticket.status === "resolved";

  return (
    <div>
      <Link to={isAdmin ? "/admin/tickets" : "/tickets"} className="mb-4 inline-flex items-center gap-1.5 text-sm font-semibold text-slate-500 hover:text-slate-700">
        <ArrowLeft size={16} /> Back to tickets
      </Link>

      <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-start">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-lg bg-brand-50 px-2.5 py-1 font-mono text-xs font-bold text-brand-700">
              {ticket.ticket_id}
            </span>
            <StatusBadge status={ticket.status} />
            <PriorityBadge priority={ticket.priority} />
          </div>
          <h1 className="mt-2 text-2xl font-bold tracking-tight text-slate-900">{ticket.title}</h1>
          <p className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-500">
            <span className="inline-flex items-center gap-1">
              <Tag size={13} /> {ticket.category_display}
            </span>
            <span className="inline-flex items-center gap-1">
              <CalendarDays size={13} /> Raised {formatDate(ticket.created_at)}
            </span>
            <span className="inline-flex items-center gap-1">
              <Clock3 size={13} /> Updated {timeAgo(ticket.updated_at)}
            </span>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {canAccept && (
            <button className="btn-primary" disabled={busy} onClick={() => run(() => acceptTicket(ticketId), "Ticket accepted and moved to In Progress.")}>
              <CheckCircle2 size={16} /> Accept ticket
            </button>
          )}
          {canManage && statusOptions.length > 0 && (
            <Select
              className="!w-auto min-w-[150px]"
              value=""
              onChange={(value) => value && run(() => updateTicket(ticketId, { status: value }), "Ticket status updated.")}
              placeholder="Change status"
              options={statusOptions}
            />
          )}
          {isAdmin && (
            <button className="btn-secondary" onClick={() => setAssignOpen(true)}>
              <UserCog size={16} /> {ticket.assigned_to ? "Reassign" : "Assign"}
            </button>
          )}
          {canResolve && (
            <button className="btn-primary !bg-emerald-600 hover:!bg-emerald-700" onClick={() => setResolutionOpen(true)}>
              <CheckCircle2 size={16} /> Resolve
            </button>
          )}
          {canClose && (
            <button className="btn-secondary" onClick={() => setCloseConfirm(true)} disabled={busy}>
              Close ticket
            </button>
          )}
          {canReopen && (
            <button className="btn-secondary" onClick={() => setReopenOpen(true)}>
              Reopen
            </button>
          )}
        </div>
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <div className="card overflow-hidden">
            <div className="flex gap-1 border-b border-slate-100 px-3 pt-3">
              {tabs.map(({ id, label, icon: Icon }) => (
                <button
                  key={id}
                  onClick={() => setTab(id)}
                  className={`inline-flex items-center gap-1.5 rounded-t-lg px-3.5 py-2.5 text-sm font-semibold transition ${
                    tab === id
                      ? "border-b-2 border-brand-600 text-brand-700"
                      : "text-slate-500 hover:text-slate-700"
                  }`}
                >
                  <Icon size={15} /> {label}
                </button>
              ))}
            </div>

            {tab === "conversation" && (
              <div>
                <div className="max-h-[480px] space-y-4 overflow-y-auto p-5">
                  {comments.length === 0 ? (
                    <p className="py-8 text-center text-sm text-slate-400">
                      No comments yet. Start the conversation below.
                    </p>
                  ) : (
                    comments.map((item) => (
                      <div key={item.id} className={`flex gap-3 ${item.is_internal ? "rounded-xl border border-amber-100 bg-amber-50/50 p-3" : ""}`}>
                        <Avatar name={item.author_detail?.full_name || item.author_detail?.email} />
                        <div className="min-w-0 flex-1">
                          <div className="flex flex-wrap items-center gap-2">
                            <p className="text-sm font-bold text-slate-800">
                              {item.author_detail?.full_name || item.author_detail?.email}
                            </p>
                            <span className="text-[11px] capitalize text-slate-400">
                              {item.author_detail?.role}
                            </span>
                            {item.is_internal && (
                              <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-700">
                                <Lock size={10} /> Internal
                              </span>
                            )}
                            <span className="text-[11px] text-slate-400">{timeAgo(item.created_at)}</span>
                          </div>
                          <p className="mt-1 whitespace-pre-wrap text-sm leading-relaxed text-slate-600">{item.body}</p>
                        </div>
                      </div>
                    ))
                  )}
                </div>

                {ticket.status !== "closed" || isAgent || isAdmin ? (
                  <form onSubmit={submitComment} className="border-t border-slate-100 bg-slate-50/50 p-4">
                    {isAgent || isAdmin ? (
                      <label className="mb-2 flex items-center gap-2 text-xs font-semibold text-slate-500">
                        <input
                          type="checkbox"
                          checked={internal}
                          onChange={(event) => setInternal(event.target.checked)}
                          className="h-3.5 w-3.5 rounded border-slate-300 text-brand-600"
                        />
                        Internal note (hidden from employees)
                      </label>
                    ) : null}
                    <div className="flex items-end gap-2">
                      <textarea
                        rows={2}
                        className="input resize-none"
                        placeholder="Write a reply…"
                        value={comment}
                        onChange={(event) => setComment(event.target.value)}
                      />
                      <button type="submit" className="btn-primary h-[46px] shrink-0" disabled={busy || !comment.trim()}>
                        {busy ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />}
                        <span className="hidden sm:inline">Send</span>
                      </button>
                    </div>
                  </form>
                ) : (
                  <p className="border-t border-slate-100 bg-slate-50/50 p-4 text-center text-xs text-slate-400">
                    This ticket is closed. Reopen it to continue the conversation.
                  </p>
                )}
              </div>
            )}

            {tab === "history" && (
              <div className="p-5">
                {history.length === 0 ? (
                  <p className="py-8 text-center text-sm text-slate-400">No history recorded yet.</p>
                ) : (
                  <ol className="relative space-y-5 border-l border-slate-200 pl-5">
                    {history.map((entry) => (
                      <li key={entry.id} className="relative">
                        <span className="absolute -left-[26px] top-1 h-3 w-3 rounded-full border-2 border-white bg-brand-500 ring-1 ring-brand-200" />
                        <div className="flex flex-wrap items-center gap-2">
                          <p className="text-sm font-semibold text-slate-800">{entry.action_display}</p>
                          <span className="text-[11px] text-slate-400">
                            {formatDate(entry.created_at)}
                          </span>
                        </div>
                        {entry.description && (
                          <p className="mt-0.5 text-sm text-slate-500">{entry.description}</p>
                        )}
                        <p className="mt-0.5 text-[11px] text-slate-400">
                          by {entry.performed_by_detail?.full_name || entry.performed_by_detail?.email || "System"}
                        </p>
                      </li>
                    ))}
                  </ol>
                )}
              </div>
            )}

            {tab === "details" && (
              <div className="space-y-6 p-5">
                <section>
                  <h3 className="text-xs font-bold uppercase tracking-wide text-slate-500">Description</h3>
                  <p className="mt-2 whitespace-pre-wrap text-sm leading-relaxed text-slate-700">{ticket.description}</p>
                </section>
                {ticket.resolution_notes && (
                  <section className="rounded-xl border border-emerald-100 bg-emerald-50/60 p-4">
                    <h3 className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-emerald-700">
                      <ShieldCheck size={14} /> Resolution notes
                    </h3>
                    <p className="mt-2 whitespace-pre-wrap text-sm leading-relaxed text-emerald-800">
                      {ticket.resolution_notes}
                    </p>
                    {ticket.resolved_at && (
                      <p className="mt-2 text-xs text-emerald-600">Resolved {formatDate(ticket.resolved_at)}</p>
                    )}
                  </section>
                )}
              </div>
            )}
          </div>
        </div>

        <aside className="space-y-4">
          <div className="card p-5">
            <h3 className="text-sm font-bold text-slate-800">Ticket information</h3>
            <dl className="mt-4 space-y-3.5">
              <InfoRow icon={User} label="Created by" value={ticket.created_by_detail?.full_name || ticket.created_by_detail?.email} />
              <InfoRow
                icon={UserCog}
                label="Assigned to"
                value={ticket.assigned_to_detail ? ticket.assigned_to_detail.full_name || ticket.assigned_to_detail.email : "Unassigned"}
              />
              <InfoRow icon={Tag} label="Category" value={ticket.category_display} />
              <InfoRow icon={Clock3} label="Status" value={humanize(ticket.status)} />
              <InfoRow icon={CalendarDays} label="Created" value={formatDate(ticket.created_at)} />
              <InfoRow icon={Clock3} label="Last updated" value={formatDate(ticket.updated_at)} />
              {ticket.reopen_count > 0 && (
                <InfoRow icon={FileText} label="Reopened" value={`${ticket.reopen_count} time${ticket.reopen_count === 1 ? "" : "s"}`} />
              )}
            </dl>
          </div>

          <div className="card p-5">
            <h3 className="text-sm font-bold text-slate-800">People</h3>
            <div className="mt-3 space-y-3">
              <PersonRow label="Requester" person={ticket.created_by_detail} />
              <PersonRow label="Agent" person={ticket.assigned_to_detail} empty="Not yet assigned" />
            </div>
          </div>
        </aside>
      </div>

      <Modal
        open={resolutionOpen}
        onClose={() => setResolutionOpen(false)}
        title="Resolve ticket"
        description="Explain what was done to resolve the issue. The requester will see this note."
        footer={
          <>
            <button className="btn-secondary" onClick={() => setResolutionOpen(false)} disabled={busy}>
              Cancel
            </button>
            <button
              className="btn-primary !bg-emerald-600 hover:!bg-emerald-700"
              disabled={busy || resolutionNotes.trim().length < 10}
              onClick={async () => {
                const ok = await run(() => resolveTicket(ticketId, resolutionNotes.trim()), "Ticket resolved.");
                if (ok) {
                  setResolutionOpen(false);
                  setResolutionNotes("");
                }
              }}
            >
              {busy && <Loader2 size={16} className="animate-spin" />} Mark resolved
            </button>
          </>
        }
      >
        <label className="label">Resolution notes</label>
        <textarea
          rows={5}
          className="input resize-y"
          placeholder="Describe the fix, any replacement parts, or follow-up actions…"
          value={resolutionNotes}
          onChange={(event) => setResolutionNotes(event.target.value)}
        />
        <p className="mt-1.5 text-xs text-slate-400">Minimum 10 characters.</p>
      </Modal>

      <Modal
        open={reopenOpen}
        onClose={() => setReopenOpen(false)}
        title="Reopen ticket"
        description="Explain why the issue is still occurring."
        footer={
          <>
            <button className="btn-secondary" onClick={() => setReopenOpen(false)} disabled={busy}>
              Cancel
            </button>
            <button
              className="btn-primary"
              disabled={busy}
              onClick={async () => {
                const ok = await run(() => reopenTicket(ticketId, reopenReason.trim()), "Ticket reopened.");
                if (ok) {
                  setReopenOpen(false);
                  setReopenReason("");
                }
              }}
            >
              {busy && <Loader2 size={16} className="animate-spin" />} Reopen ticket
            </button>
          </>
        }
      >
        <label className="label">Reason (optional)</label>
        <textarea
          rows={4}
          className="input resize-y"
          placeholder="The issue started happening again…"
          value={reopenReason}
          onChange={(event) => setReopenReason(event.target.value)}
        />
      </Modal>

      <ConfirmDialog
        open={closeConfirm}
        onClose={() => setCloseConfirm(false)}
        onConfirm={async () => {
          const ok = await run(() => closeTicket(ticketId), "Ticket closed.");
          if (ok) setCloseConfirm(false);
        }}
        title="Close this ticket?"
        message="Closing confirms the issue is fully resolved. The requester can still reopen it if needed."
        confirmLabel="Close ticket"
        loading={busy}
      />

      <Modal
        open={assignOpen}
        onClose={() => setAssignOpen(false)}
        title={ticket.assigned_to ? "Reassign ticket" : "Assign ticket"}
        description="Choose the support agent who should handle this request."
        footer={
          <>
            <button className="btn-secondary" onClick={() => setAssignOpen(false)} disabled={busy}>
              Cancel
            </button>
            <button
              className="btn-primary"
              disabled={busy || !selectedAgent}
              onClick={async () => {
                const ok = await run(() => assignTicket(ticketId, Number(selectedAgent)), "Ticket assigned.");
                if (ok) {
                  setAssignOpen(false);
                  setSelectedAgent("");
                }
              }}
            >
              {busy && <Loader2 size={16} className="animate-spin" />} Assign ticket
            </button>
          </>
        }
      >
        <label className="label">Support agent</label>
        <select
          className="input"
          value={selectedAgent}
          onChange={(event) => setSelectedAgent(event.target.value)}
        >
          <option value="">Select an agent…</option>
          {agents.map((agent) => (
            <option key={agent.id} value={agent.id}>
              {agent.full_name} ({agent.email})
            </option>
          ))}
        </select>
        {agents.length === 0 && (
          <p className="mt-2 text-xs text-amber-600">
            No agents are available. Create an agent account from User Management first.
          </p>
        )}
      </Modal>
    </div>
  );
}

function InfoRow({ icon: Icon, label, value }) {
  return (
    <div className="flex items-start gap-3">
      <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-slate-100 text-slate-500">
        <Icon size={14} />
      </div>
      <div className="min-w-0">
        <dt className="text-[11px] font-semibold uppercase tracking-wide text-slate-400">{label}</dt>
        <dd className="truncate text-sm font-medium text-slate-700">{value || "—"}</dd>
      </div>
    </div>
  );
}

function PersonRow({ label, person, empty }) {
  return (
    <div>
      <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-400">{label}</p>
      {person ? (
        <div className="mt-1 flex items-center gap-2.5">
          <Avatar size="sm" name={person.full_name || person.email} />
          <div className="min-w-0">
            <p className="truncate text-sm font-semibold text-slate-800">{person.full_name || person.email}</p>
            <p className="truncate text-xs text-slate-400">{person.email}</p>
          </div>
        </div>
      ) : (
        <p className="mt-1 text-sm italic text-slate-400">{empty}</p>
      )}
    </div>
  );
}
