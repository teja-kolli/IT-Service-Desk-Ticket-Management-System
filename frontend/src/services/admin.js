import api from "./api";

export async function fetchUsers(params = {}) {
  const { data } = await api.get("/admin/users/", { params });
  return data;
}

export async function createUser(payload) {
  const { data } = await api.post("/admin/users/", payload);
  return data;
}

export async function updateUser(id, payload) {
  const { data } = await api.patch(`/admin/users/${id}/`, payload);
  return data;
}

export async function fetchAgents() {
  const { data } = await api.get("/admin/agents/");
  return data;
}

export async function fetchAnalytics() {
  const { data } = await api.get("/admin/analytics/");
  return data;
}

export async function fetchAuditLog(params = {}) {
  const { data } = await api.get("/admin/audit/", { params });
  return data;
}

export async function fetchNotifications() {
  const { data } = await api.get("/notifications/");
  return data;
}

export async function markNotificationRead(id) {
  const { data } = await api.patch(`/notifications/${id}/read/`);
  return data;
}

export async function markAllNotificationsRead() {
  const { data } = await api.post("/notifications/read-all/");
  return data;
}
