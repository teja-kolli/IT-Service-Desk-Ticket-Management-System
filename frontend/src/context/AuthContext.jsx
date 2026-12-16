import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { tokenStore } from "../services/api.js";
import { fetchMe, loginRequest, logoutRequest, registerRequest, updateMe } from "../services/auth.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadUser = useCallback(async () => {
    if (!tokenStore.getAccess()) {
      setUser(null);
      setLoading(false);
      return null;
    }
    try {
      const profile = await fetchMe();
      setUser(profile);
      return profile;
    } catch {
      tokenStore.clear();
      setUser(null);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadUser();
    const onLogout = () => setUser(null);
    window.addEventListener("auth:logout", onLogout);
    return () => window.removeEventListener("auth:logout", onLogout);
  }, [loadUser]);

  const login = useCallback(async (credentials) => {
    const profile = await loginRequest(credentials);
    setUser(profile);
    return profile;
  }, []);

  const register = useCallback(async (payload) => registerRequest(payload), []);

  const logout = useCallback(async () => {
    await logoutRequest();
    setUser(null);
    window.dispatchEvent(new Event("auth:logout"));
  }, []);

  const saveProfile = useCallback(async (payload) => {
    const updated = await updateMe(payload);
    setUser(updated);
    return updated;
  }, []);

  const value = useMemo(
    () => ({
      user,
      loading,
      isAuthenticated: Boolean(user),
      role: user?.role || null,
      isAdmin: user?.role === "admin",
      isAgent: user?.role === "agent",
      isEmployee: user?.role === "employee",
      login,
      register,
      logout,
      saveProfile,
      refreshUser: loadUser,
    }),
    [user, loading, login, register, logout, saveProfile, loadUser]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used inside AuthProvider");
  return context;
}
