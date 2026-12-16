import { useAuth } from "../context/AuthContext.jsx";
import EmployeeDashboard from "./dashboard/EmployeeDashboard.jsx";
import AgentDashboard from "./dashboard/AgentDashboard.jsx";
import AdminDashboard from "./dashboard/AdminDashboard.jsx";

export default function DashboardPage() {
  const { role } = useAuth();
  if (role === "admin") return <AdminDashboard />;
  if (role === "agent") return <AgentDashboard />;
  return <EmployeeDashboard />;
}
