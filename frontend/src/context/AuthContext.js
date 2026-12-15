"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, clearToken, getRefreshToken, getToken, setToken } from "@/services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    if (!getToken() && !getRefreshToken()) {
      setUser(null);
      setLoading(false);
      return null;
    }
    try {
      const me = await api("/auth/me");
      setUser(me);
      return me;
    } catch {
      clearToken();
      setUser(null);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const acceptSession = useCallback((data) => {
    setToken(data.access_token, data.refresh_token);
    setUser(data.user);
    return data.user;
  }, []);

  const login = useCallback(
    async (email, password) => {
      const data = await api("/auth/login", {
        method: "POST",
        body: { email, password },
        auth: false,
      });
      return acceptSession(data);
    },
    [acceptSession]
  );

  const logout = useCallback(() => {
    const refreshToken = getRefreshToken();
    if (refreshToken) {
      api("/auth/logout", {
        method: "POST",
        body: { refresh_token: refreshToken },
        auth: false,
      }).catch(() => {});
    }
    clearToken();
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, refresh, acceptSession }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return context;
}
