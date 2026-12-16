import { priorityDot, priorityStyles, roleStyles, statusStyles } from "../utils/badges.js";
import { humanize } from "../utils/format.js";

export function StatusBadge({ status }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ring-inset ${
        statusStyles[status] || "bg-slate-100 text-slate-600 ring-slate-500/20"
      }`}
    >
      <span className="h-1.5 w-1.5 rounded-full bg-current opacity-70" />
      {humanize(status)}
    </span>
  );
}

export function PriorityBadge({ priority, dot = true }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ring-inset ${
        priorityStyles[priority] || "bg-slate-100 text-slate-600 ring-slate-500/20"
      }`}
    >
      {dot && <span className={`h-1.5 w-1.5 rounded-full ${priorityDot[priority] || "bg-slate-400"}`} />}
      {humanize(priority)}
    </span>
  );
}

export function RoleBadge({ role }) {
  return (
    <span
      className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ring-inset ${
        roleStyles[role] || roleStyles.employee
      }`}
    >
      {humanize(role)}
    </span>
  );
}
