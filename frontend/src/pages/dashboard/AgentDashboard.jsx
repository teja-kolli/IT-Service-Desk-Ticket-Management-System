import { Link } from "react-router-dom";
import {
  ArrowRight,
  CheckCircle2,
  CircleDot,
  Clock3,
  Inbox,
  ShieldAlert,
  Ticket,
  UserCheck,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext.jsx";
import { useFetch } from "../../hooks/useFetch.js";
import { fetchDashboard } from "../../services/dashboard.js";
import StatCard from "../../components/StatCard.jsx";
import { ChartCard, DonutChart, HorizontalBars, TrendChart, WorkloadChart } from "../../components/Charts.jsx";
import RecentTickets from "../../components/RecentTickets.jsx";
import { ErrorState, Spinner } from "../../components/Feedback.jsx";

export default function AgentDashboard() {
  const { user, isAdmin } = useAuth();
  const { data, loading, error, reload } = useFetch(() => fetchDashboard(isAdmin ? "admin" : "agent"));
  const stats = data?.stats || {};

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="page-title">Agent workspace</h1>
          <p className="page-subtitle">
            Welcome back, {user?.full_name?.split(" ")[0] || "agent"}. Here is your support queue.
          </p>
        </div>
        <Link to="/tickets" className="btn-primary">
          <Inbox size={16} /> Open ticket queue
        </Link>
      </div>

      {error && <ErrorState message={error} onRetry={reload} />}

      {loading ? (
        <Spinner />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-6">
            <StatCard label="Assigned" value={stats.assigned} icon={UserCheck} tone="violet" />
            <StatCard label="Open" value={stats.open} icon={CircleDot} tone="sky" />
            <StatCard label="In progress" value={stats.in_progress} icon={Clock3} tone="amber" />
            <StatCard label="Pending" value={stats.pending} icon={Ticket} tone="slate" />
            <StatCard label="Resolved" value={stats.resolved} icon={CheckCircle2} tone="emerald" />
            <StatCard label="Critical" value={stats.critical} icon={ShieldAlert} tone="rose" />
          </div>

          <div className="grid gap-4 lg:grid-cols-3">
            <ChartCard title="Resolution trend" subtitle="Tickets over the last 12 months" className="lg:col-span-2">
              <TrendChart data={data?.charts?.monthly_trends || []} />
            </ChartCard>
            <ChartCard title="Queue by status" subtitle="Your workload at a glance">
              <DonutChart data={data?.charts?.by_status || []} />
            </ChartCard>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <ChartCard title="Tickets by priority" subtitle="Triage by urgency">
              <HorizontalBars data={data?.charts?.by_priority || []} color="#f59e0b" />
            </ChartCard>
            <ChartCard title="Tickets by category" subtitle="Common request types">
              <HorizontalBars data={data?.charts?.by_category || []} color="#3b66f5" />
            </ChartCard>
          </div>

          {isAdmin && data?.workload?.length > 0 && (
            <ChartCard title="Agent workload" subtitle="Active vs resolved tickets per agent">
              <WorkloadChart data={data.workload} />
            </ChartCard>
          )}

          <RecentTickets tickets={data?.recent_tickets || []} title="Recently assigned" />

          <div className="flex flex-col items-start justify-between gap-3 rounded-2xl border border-slate-200 bg-white px-5 py-4 sm:flex-row sm:items-center">
            <div>
              <p className="text-sm font-bold text-slate-800">Keep your queue moving</p>
              <p className="text-xs text-slate-500">Prioritize critical tickets first and keep requesters informed.</p>
            </div>
            <Link to="/tickets?status=assigned" className="inline-flex items-center gap-1 text-sm font-semibold text-brand-600 hover:text-brand-700">
              Review assigned tickets <ArrowRight size={15} />
            </Link>
          </div>
        </>
      )}
    </div>
  );
}
