import api from "./api";

export const CATEGORIES = [
  { value: "hardware", label: "Hardware" },
  { value: "software", label: "Software" },
  { value: "network", label: "Network" },
  { value: "wifi", label: "Wi-Fi" },
  { value: "email_account", label: "Email and Account Access" },
  { value: "security", label: "Security" },
  { value: "other", label: "Other" },
];

export const PRIORITIES = [
  { value: "low", label: "Low" },
  { value: "medium", label: "Medium" },
  { value: "high", label: "High" },
  { value: "critical", label: "Critical" },
];

export const STATUSES = [
  { value: "open", label: "Open" },
  { value: "assigned", label: "Assigned" },
  { value: "in_progress", label: "In Progress" },
  { value: "pending", label: "Pending" },
  { value: "resolved", label: "Resolved" },
  { value: "closed", label: "Closed" },
];

export const STATUS_TRANSITIONS = {
  open: ["assigned", "closed"],
  assigned: ["in_progress", "pending", "open"],
  in_progress: ["pending", "resolved", "assigned"],
  pending: ["in_progress", "resolved"],
  resolved: ["closed", "open"],
  closed: ["open"],
};

export async function fetchTickets(params = {}) {
  const { data } = await api.get("/tickets/", { params });
  return data;
}

export async function fetchTicket(ticketId) {
  const { data } = await api.get(`/tickets/${ticketId}/`);
  return data;
}

export async function createTicket(payload) {
  const { data } = await api.post("/tickets/", payload);
  return data;
}

export async function updateTicket(ticketId, payload) {
  const { data } = await api.patch(`/tickets/${ticketId}/`, payload);
  return data;
}

export async function assignTicket(ticketId, agentId) {
  const { data } = await api.post(`/tickets/${ticketId}/assign/`, { agent: agentId });
  return data;
}

export async function acceptTicket(ticketId) {
  const { data } = await api.post(`/tickets/${ticketId}/accept/`);
  return data;
}

export async function resolveTicket(ticketId, resolutionNotes) {
  const { data } = await api.post(`/tickets/${ticketId}/resolve/`, {
    resolution_notes: resolutionNotes,
  });
  return data;
}

export async function closeTicket(ticketId) {
  const { data } = await api.post(`/tickets/${ticketId}/close/`);
  return data;
}

export async function reopenTicket(ticketId, reason) {
  const { data } = await api.post(`/tickets/${ticketId}/reopen/`, { reason });
  return data;
}

export async function fetchHistory(ticketId) {
  const { data } = await api.get(`/tickets/${ticketId}/history/`);
  return data;
}

export async function fetchComments(ticketId) {
  const { data } = await api.get(`/tickets/${ticketId}/comments/`);
  return data;
}

export async function addComment(ticketId, payload) {
  const { data } = await api.post(`/tickets/${ticketId}/comments/`, payload);
  return data;
}
