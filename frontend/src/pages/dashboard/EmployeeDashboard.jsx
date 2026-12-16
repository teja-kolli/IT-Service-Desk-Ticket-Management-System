import { Link } from "react-router-dom";
import {
  ArrowRight,
  CheckCircle2,
  CircleDot,
  Clock3,
  PlusCircle,
  ShieldAlert,
  Ticket,
  UserCheck,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext.jsx";
import { useFetch } from "../../hooks/useFetch.js";
import { fetchDashboard } from "../../services/dashboard.js";
import StatCard from "../../components/StatCard.jsx";
import { ChartCard, DonutChart, HorizontalBars, TrendChart } from "../../components/Charts.jsx";
import RecentTickets from "../../components/RecentTickets.jsx";
import { ErrorState, Spinner } from "../../components/Feedback.jsx";

export default function EmployeeDashboard() {
  const { user } = useAuth();
  const { data, loading, error, reload } = useFetch(() => fetchDashboard("employee"));
  const stats = data?.stats || {};

  return (
    <div className="space-y-6">
      <div className="relative overflow-hidden rounded-2xl bg-brand-950 px-6 py-7 text-white sm:px-8">
        <div className="absolute -right-16 -top-16 h-64 w-64 rounded-full bg-brand-600/40 blur-3xl" />
        <div className="relative flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-xs font-semibold uppercase tracking-widest text-brand-200">Employee portal</p>
            <h1 className="mt-1 text-2xl font-extrabold tracking-tight">
              Hello, {user?.full_name?.split(" ")[0] || "there"} 👋
            </h1>
            <p className="mt-1 max-w-lg text-sm text-brand-100/80">
              Raise a new request or follow the progress of your existing IT tickets.
            </p>
          </div>
          <Link to="/tickets/create" className="btn bg-white text-brand-800 hover:bg-brand-50">
            <PlusCircle size={16} /> New ticket
          </Link>
        </div>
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

          <div className="grid gap-4 lg:grid-cols-3">
            <ChartCard title="Monthly ticket trends" subtitle="Your requests over the last 12 months" className="lg:col-span-2">
              <TrendChart data={data?.charts?.monthly_trends || []} />
            </ChartCard>
            <ChartCard title="Tickets by status" subtitle="Current distribution">
              <DonutChart data={data?.charts?.by_status || []} />
            </ChartCard>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <ChartCard title="Tickets by priority" subtitle="How urgent your requests are">
              <HorizontalBars data={data?.charts?.by_priority || []} color="#f59e0b" />
            </ChartCard>
            <ChartCard title="Tickets by category" subtitle="Where your requests come from">
              <HorizontalBars data={data?.charts?.by_category || []} color="#8b5cf6" />
            </ChartCard>
          </div>

          <RecentTickets tickets={data?.recent_tickets || []} title="Your recent tickets" />

          <div className="flex flex-col items-start justify-between gap-3 rounded-2xl border border-brand-100 bg-brand-50/60 px-5 py-4 sm:flex-row sm:items-center">
            <div>
              <p className="text-sm font-bold text-brand-900">Need help with something else?</p>
              <p className="text-xs text-brand-700/70">Submit a ticket and our IT team will take it from there.</p>
            </div>
            <Link to="/tickets/create" className="inline-flex items-center gap-1 text-sm font-semibold text-brand-700 hover:text-brand-800">
              Create a ticket <ArrowRight size={15} />
            </Link>
          </div>
        </>
      )}
    </div>
  );
}
