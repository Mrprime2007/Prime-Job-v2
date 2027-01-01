"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiFetch, clearTokens, getAccessToken, setTokens } from "@/lib/api";
import { unregisterPushNotifications } from "@/lib/pushNotifications";
import { User, UserRole } from "@/types";

export interface RegisterResponse {
  detail: string;
  email: string;
  requires_verification: boolean;
  expires_in?: number;
  dev_code?: string;
}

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
    accepted_privacy_policy: boolean;
  }) => Promise<RegisterResponse>;
  verifyEmail: (email: string, code: string) => Promise<User>;
  resendVerificationCode: (email: string) => Promise<{ detail: string; dev_code?: string }>;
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
    accepted_privacy_policy: boolean;
  }) => {
    return apiFetch<RegisterResponse>("/auth/register/", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  };

  const verifyEmail = async (email: string, code: string) => {
    const res = await apiFetch<{ access: string; refresh: string; user: User }>(
      "/auth/email-verification/confirm/",
      {
        method: "POST",
        body: JSON.stringify({ email, code }),
      }
    );
    setTokens(res.access, res.refresh);
    setUser(res.user);
    await refreshMe();
    return res.user;
  };

  const resendVerificationCode = async (email: string) => {
    return apiFetch<{ detail: string; dev_code?: string }>("/auth/email-verification/", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
  };

  const logout = async () => {
    const refresh =
      typeof window !== "undefined" ? localStorage.getItem("primejob_refresh") : null;
    try {
      await unregisterPushNotifications();
    } catch {
      // best-effort
    }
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
      value={{
        user,
        profile,
        loading,
        login,
        register,
        verifyEmail,
        resendVerificationCode,
        logout,
        refreshMe,
      }}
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
