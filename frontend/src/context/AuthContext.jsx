import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiRequest, setMemoryCsrfToken } from "../services/apiClient";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [wakingUp, setWakingUp] = useState(false);

  const refreshUser = useCallback(async () => {
    if (!document.cookie.includes("sb_csrf=")) {
      setUser(null);
      setMemoryCsrfToken("");
      setLoading(false);
      setWakingUp(false);
      return null;
    }
    const timer = setTimeout(() => setWakingUp(true), 3500);
    try {
      const data = await apiRequest("/auth/me");
      setUser(data.user);
      setMemoryCsrfToken(data.csrf_token);
      return data.user;
    } catch {
      setUser(null);
      setMemoryCsrfToken("");
      return null;
    } finally {
      clearTimeout(timer);
      setWakingUp(false);
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const login = async (credentials) => {
    const data = await apiRequest("/auth/login", { method: "POST", body: credentials });
    setUser(data.user);
    setMemoryCsrfToken(data.csrf_token);
    return data.user;
  };

  const register = async (payload) => {
    const data = await apiRequest("/auth/register", { method: "POST", body: payload });
    setUser(data.user);
    setMemoryCsrfToken(data.csrf_token);
    return data.user;
  };

  const logout = async () => {
    try {
      await apiRequest("/auth/logout", { method: "POST" });
    } finally {
      setUser(null);
      setMemoryCsrfToken("");
    }
  };

  return (
    <AuthContext.Provider value={{ user, loading, wakingUp, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
