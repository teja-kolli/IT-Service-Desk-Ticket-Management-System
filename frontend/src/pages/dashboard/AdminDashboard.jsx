import { Link } from "react-router-dom";
import {
  ArrowRight,
  BarChart3,
  CheckCircle2,
  CircleDot,
  Clock3,
  ShieldAlert,
  Ticket,
  UserCheck,
  Users,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext.jsx";
import { useFetch } from "../../hooks/useFetch.js";
import { fetchDashboard } from "../../services/dashboard.js";
import StatCard from "../../components/StatCard.jsx";
import { ChartCard, DonutChart, HorizontalBars, TrendChart, WorkloadChart } from "../../components/Charts.jsx";
import RecentTickets from "../../components/RecentTickets.jsx";
import { ErrorState, Spinner } from "../../components/Feedback.jsx";

const quickLinks = [
  { to: "/admin/users", label: "User management", icon: Users, text: "Create, edit, and deactivate accounts." },
  { to: "/admin/agents", label: "Agent management", icon: UserCheck, text: "Review agent workload and assignment." },
  { to: "/admin/analytics", label: "Analytics & audit", icon: BarChart3, text: "Inspect trends and the audit trail." },
];

export default function AdminDashboard() {
  const { user } = useAuth();
  const { data, loading, error, reload } = useFetch(() => fetchDashboard("admin"));
  const stats = data?.stats || {};
  const users = data?.users || {};

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="page-title">Administrator overview</h1>
          <p className="page-subtitle">
            Welcome back, {user?.full_name?.split(" ")[0] || "admin"}. Full visibility across tickets and users.
          </p>
        </div>
        <Link to="/admin/tickets" className="btn-primary">
          <Ticket size={16} /> Manage tickets
        </Link>
      </div>

      {error && <ErrorState message={error} onRetry={reload} />}

      {loading ? (
        <Spinner />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-6">
            <StatCard label="Total tickets" value={stats.total} icon={Ticket} tone="brand" />
            <StatCard label="Open" value={stats.open} icon={CircleDot} tone="sky" />
            <StatCard label="Assigned" value={stats.assigned} icon={UserCheck} tone="violet" />
            <StatCard label="In progress" value={stats.in_progress} icon={Clock3} tone="amber" />
            <StatCard label="Resolved" value={stats.resolved} icon={CheckCircle2} tone="emerald" />
            <StatCard label="Critical" value={stats.critical} icon={ShieldAlert} tone="rose" />
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <div className="card p-5">
              <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Employees</p>
              <p className="mt-1 text-2xl font-bold text-slate-900">{users.employees ?? 0}</p>
              <p className="mt-0.5 text-xs text-slate-400">of {users.total ?? 0} total users</p>
            </div>
            <div className="card p-5">
              <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Support agents</p>
              <p className="mt-1 text-2xl font-bold text-slate-900">{users.agents ?? 0}</p>
              <p className="mt-0.5 text-xs text-slate-400">handling active requests</p>
            </div>
            <div className="card p-5">
              <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Administrators</p>
              <p className="mt-1 text-2xl font-bold text-slate-900">{users.admins ?? 0}</p>
              <p className="mt-0.5 text-xs text-slate-400">with platform-wide access</p>
            </div>
          </div>

          <div className="grid gap-4 lg:grid-cols-3">
            <ChartCard title="Monthly ticket volume" subtitle="All tickets over the last 12 months" className="lg:col-span-2">
              <TrendChart data={data?.charts?.monthly_trends || []} />
            </ChartCard>
            <ChartCard title="Tickets by status" subtitle="Operational distribution">
              <DonutChart data={data?.charts?.by_status || []} />
            </ChartCard>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <ChartCard title="Agent workload" subtitle="Active vs resolved per agent">
              <WorkloadChart data={data?.workload || []} />
            </ChartCard>
            <ChartCard title="Tickets by priority" subtitle="Urgency across the organization">
              <HorizontalBars data={data?.charts?.by_priority || []} color="#f43f5e" />
            </ChartCard>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <RecentTickets tickets={data?.recent_tickets || []} title="Latest tickets" linkTo="/admin/tickets" />
            <div className="card p-5">
              <h3 className="mb-3 text-sm font-bold text-slate-800">Quick actions</h3>
              <div className="space-y-2">
                {quickLinks.map(({ to, label, icon: Icon, text }) => (
                  <Link
                    key={to}
                    to={to}
                    className="flex items-center gap-3 rounded-xl border border-slate-100 px-3.5 py-3 transition hover:border-brand-200 hover:bg-brand-50/40"
                  >
                    <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
                      <Icon size={17} />
                    </div>
                    <div className="min-w-0 flex-1">
                      <p className="text-sm font-semibold text-slate-800">{label}</p>
                      <p className="truncate text-xs text-slate-400">{text}</p>
                    </div>
                    <ArrowRight size={15} className="text-slate-300" />
                  </Link>
                ))}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
