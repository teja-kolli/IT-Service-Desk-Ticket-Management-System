import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import AuthLayout from "./layouts/AuthLayout.jsx";
import AppLayout from "./layouts/AppLayout.jsx";
import ProtectedRoute from "./components/ProtectedRoute.jsx";
import { Spinner } from "./components/Feedback.jsx";

const LoginPage = lazy(() => import("./pages/LoginPage.jsx"));
const RegisterPage = lazy(() => import("./pages/RegisterPage.jsx"));
const DashboardPage = lazy(() => import("./pages/DashboardPage.jsx"));
const TicketsPage = lazy(() => import("./pages/TicketsPage.jsx"));
const TicketDetailPage = lazy(() => import("./pages/TicketDetailPage.jsx"));
const CreateTicketPage = lazy(() => import("./pages/CreateTicketPage.jsx"));
const ProfilePage = lazy(() => import("./pages/ProfilePage.jsx"));
const UserManagementPage = lazy(() => import("./pages/admin/UserManagementPage.jsx"));
const AgentManagementPage = lazy(() => import("./pages/admin/AgentManagementPage.jsx"));
const AnalyticsPage = lazy(() => import("./pages/admin/AnalyticsPage.jsx"));
const AuditHistoryPage = lazy(() => import("./pages/admin/AuditHistoryPage.jsx"));
const NotFoundPage = lazy(() => import("./pages/NotFoundPage.jsx"));

export default function App() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center bg-slate-50">
          <Spinner label="Loading workspace…" className="py-0" />
        </div>
      }
    >
      <Routes>
        <Route element={<AuthLayout />}>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
        </Route>

        <Route
          element={
            <ProtectedRoute>
              <AppLayout />
            </ProtectedRoute>
          }
        >
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/tickets" element={<TicketsPage />} />
          <Route path="/tickets/create" element={<CreateTicketPage />} />
          <Route path="/tickets/:ticketId" element={<TicketDetailPage />} />
          <Route path="/profile" element={<ProfilePage />} />

          <Route
            path="/admin/tickets"
            element={
              <ProtectedRoute roles={["admin"]}>
                <TicketsPage adminView />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/users"
            element={
              <ProtectedRoute roles={["admin"]}>
                <UserManagementPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/agents"
            element={
              <ProtectedRoute roles={["admin"]}>
                <AgentManagementPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/analytics"
            element={
              <ProtectedRoute roles={["admin"]}>
                <AnalyticsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin/audit"
            element={
              <ProtectedRoute roles={["admin"]}>
                <AuditHistoryPage />
              </ProtectedRoute>
            }
          />
        </Route>

        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </Suspense>
  );
}
