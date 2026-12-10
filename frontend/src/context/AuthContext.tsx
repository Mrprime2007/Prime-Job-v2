"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiFetch, clearTokens, getAccessToken, setTokens } from "@/lib/api";
import { User, UserRole } from "@/types";

interface AuthContextValue {
  user: User | null;
  profile: Record<string, unknown> | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<User>;
  register: (payload: {
    email: string;
    password: string;
    first_name: string;
    last_name: string;
    role: UserRole;
    city?: string;
    phone?: string;
    company_name?: string;
    business_name?: string;
  }) => Promise<User>;
  logout: () => Promise<void>;
  refreshMe: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [profile, setProfile] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshMe = useCallback(async () => {
    const token = getAccessToken();
    if (!token) {
      setUser(null);
      setProfile(null);
      setLoading(false);
      return;
    }
    try {
      const data = await apiFetch<User & { profile?: Record<string, unknown> }>("/auth/me/");
      setUser(data);
      setProfile(data.profile || null);
    } catch {
      clearTokens();
      setUser(null);
      setProfile(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshMe();
  }, [refreshMe]);

  const login = async (email: string, password: string) => {
    const res = await apiFetch<{ access: string; refresh: string; user: User }>(
      "/auth/login/",
      {
        method: "POST",
        body: JSON.stringify({ email, password }),
      }
    );
    setTokens(res.access, res.refresh);
    setUser(res.user);
    await refreshMe();
    return res.user;
  };

  const register = async (payload: {
    email: string;
    password: string;
    first_name: string;
    last_name: string;
    role: UserRole;
    city?: string;
    phone?: string;
    company_name?: string;
    business_name?: string;
  }) => {
    const res = await apiFetch<{ access: string; refresh: string; user: User }>(
      "/auth/register/",
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    );
    setTokens(res.access, res.refresh);
    setUser(res.user);
    await refreshMe();
    return res.user;
  };

  const logout = async () => {
    const refresh =
      typeof window !== "undefined" ? localStorage.getItem("primejob_refresh") : null;
    try {
      if (refresh) {
        await apiFetch("/auth/logout/", {
          method: "POST",
          body: JSON.stringify({ refresh }),
        });
      }
    } catch {
      // ignore
    }
    clearTokens();
    setUser(null);
    setProfile(null);
  };

  return (
    <AuthContext.Provider
      value={{ user, profile, loading, login, register, logout, refreshMe }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth doit être utilisé dans AuthProvider.");
  return ctx;
}
