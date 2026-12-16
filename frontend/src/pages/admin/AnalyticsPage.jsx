import { useFetch } from "../../hooks/useFetch.js";
import { fetchAnalytics } from "../../services/admin.js";
import PageHeader from "../../components/PageHeader.jsx";
import StatCard from "../../components/StatCard.jsx";
import { ChartCard, DonutChart, HorizontalBars, TrendChart, WorkloadChart } from "../../components/Charts.jsx";
import { ErrorState, Spinner } from "../../components/Feedback.jsx";
import { CheckCircle2, Clock3, ShieldAlert, Ticket, UserCheck, Users } from "lucide-react";

export default function AnalyticsPage() {
  const { data, loading, error, reload } = useFetch(fetchAnalytics);
  const stats = data?.stats || {};
  const users = data?.users || {};
  const charts = data?.charts || {};
  const resolutionRate = stats.total ? Math.round(((stats.resolved + stats.closed) / stats.total) * 100) : 0;

  return (
    <div>
      <PageHeader
        title="Analytics"
        subtitle="Organization-wide ticket metrics, trends, and agent performance."
      />

      {error && <ErrorState message={error} onRetry={reload} />}
      {loading ? (
        <Spinner />
      ) : (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-6">
            <StatCard label="Total tickets" value={stats.total} icon={Ticket} tone="brand" />
            <StatCard label="Open" value={stats.open} icon={Clock3} tone="sky" />
            <StatCard label="Assigned" value={stats.assigned} icon={UserCheck} tone="violet" />
            <StatCard label="Resolved" value={stats.resolved} icon={CheckCircle2} tone="emerald" />
            <StatCard label="Critical" value={stats.critical} icon={ShieldAlert} tone="rose" />
            <StatCard label="Resolution rate" value={`${resolutionRate}%`} icon={CheckCircle2} tone="emerald" hint="Resolved + closed" />
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <div className="card p-5">
              <div className="flex items-center gap-2 text-slate-400">
                <Users size={16} />
                <p className="text-xs font-semibold uppercase tracking-wide">Platform users</p>
              </div>
              <p className="mt-2 text-2xl font-bold text-slate-900">{users.total ?? 0}</p>
              <p className="mt-1 text-xs text-slate-400">
                {users.employees ?? 0} employees · {users.agents ?? 0} agents · {users.admins ?? 0} admins
              </p>
            </div>
            <div className="card p-5">
              <div className="flex items-center gap-2 text-slate-400">
                <Clock3 size={16} />
                <p className="text-xs font-semibold uppercase tracking-wide">Pending review</p>
              </div>
              <p className="mt-2 text-2xl font-bold text-slate-900">{stats.pending ?? 0}</p>
              <p className="mt-1 text-xs text-slate-400">Tickets awaiting input or action</p>
            </div>
            <div className="card p-5">
              <div className="flex items-center gap-2 text-slate-400">
                <CheckCircle2 size={16} />
                <p className="text-xs font-semibold uppercase tracking-wide">Closed</p>
              </div>
              <p className="mt-2 text-2xl font-bold text-slate-900">{stats.closed ?? 0}</p>
              <p className="mt-1 text-xs text-slate-400">Fully completed tickets</p>
            </div>
          </div>

          <div className="grid gap-4 lg:grid-cols-3">
            <ChartCard title="Monthly ticket volume" subtitle="Created tickets over the last 12 months" className="lg:col-span-2">
              <TrendChart data={charts.monthly_trends || []} />
            </ChartCard>
            <ChartCard title="Status distribution" subtitle="Where tickets currently sit">
              <DonutChart data={charts.by_status || []} />
            </ChartCard>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <ChartCard title="Tickets by category" subtitle="Demand by request type">
              <HorizontalBars data={charts.by_category || []} color="#8b5cf6" />
            </ChartCard>
            <ChartCard title="Tickets by priority" subtitle="Urgency profile">
              <HorizontalBars data={charts.by_priority || []} color="#f43f5e" />
            </ChartCard>
          </div>

          <ChartCard title="Agent workload" subtitle="Active vs resolved tickets per support agent">
            <WorkloadChart data={data?.workload || []} />
          </ChartCard>
        </div>
      )}
    </div>
  );
}
