import api, { tokenStore } from "./api";

export async function loginRequest(credentials) {
  const { data } = await api.post("/auth/login/", credentials);
  tokenStore.setTokens(data);
  return data.user;
}

export async function registerRequest(payload) {
  const { data } = await api.post("/auth/register/", payload);
  return data;
}

export async function fetchMe() {
  const { data } = await api.get("/auth/me/");
  return data;
}

export async function updateMe(payload) {
  const { data } = await api.patch("/auth/me/", payload);
  return data;
}

export async function logoutRequest() {
  tokenStore.clear();
}
