import api from "./api";

export async function fetchDashboard(role) {
  const endpoint = role === "admin" ? "/dashboard/admin/" : role === "agent" ? "/dashboard/agent/" : "/dashboard/employee/";
  const { data } = await api.get(endpoint);
  return data;
}
