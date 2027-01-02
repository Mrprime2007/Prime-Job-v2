const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("primejob_access");
}

export function setTokens(access: string, refresh: string) {
  if (typeof window === "undefined") return;
  localStorage.setItem("primejob_access", access);
  localStorage.setItem("primejob_refresh", refresh);
}

export function clearTokens() {
  if (typeof window === "undefined") return;
  localStorage.removeItem("primejob_access");
  localStorage.removeItem("primejob_refresh");
}

async function tryRefreshToken(): Promise<string | null> {
  if (typeof window === "undefined") return null;
  const refresh = localStorage.getItem("primejob_refresh");
  if (!refresh) return null;
  try {
    const res = await fetch(`${API_BASE}/auth/refresh/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh }),
    });
    if (!res.ok) {
      clearTokens();
      return null;
    }
    const data = await res.json();
    if (data.access) {
      localStorage.setItem("primejob_access", data.access);
      if (data.refresh) {
        localStorage.setItem("primejob_refresh", data.refresh);
      }
      return data.access;
    }
  } catch {
    return null;
  }
  return null;
}

export class ApiError extends Error {
  status: number;
  data: Record<string, unknown> | null;

  constructor(message: string, status: number, data: Record<string, unknown> | null = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.data = data;
  }
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
  retry = true
): Promise<T> {
  const token = getAccessToken();
  const isFormData =
    typeof FormData !== "undefined" && options.body instanceof FormData;

  const headers: Record<string, string> = {
    ...(isFormData ? {} : { "Content-Type": "application/json" }),
    ...(options.headers as Record<string, string>),
  };

  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 401 && retry) {
    const refreshed = await tryRefreshToken();
    if (refreshed) {
      return apiFetch<T>(path, options, false);
    }
  }

  if (!res.ok) {
    let errorDetail = `Erreur ${res.status}`;
    let errorBody: Record<string, unknown> | null = null;
    try {
      const parsed = await res.json();
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
        errorBody = parsed as Record<string, unknown>;
      }
      if (typeof parsed === "string") errorDetail = parsed;
      else if (errorBody?.detail) errorDetail = String(errorBody.detail);
      else if (Array.isArray(errorBody?.non_field_errors)) {
        errorDetail = (errorBody.non_field_errors as unknown[]).join(" ");
      } else if (errorBody) {
        const firstKey = Object.keys(errorBody)[0];
        if (firstKey) {
          const val = errorBody[firstKey];
          errorDetail = `${firstKey}: ${Array.isArray(val) ? val.join(", ") : String(val)}`;
        }
      }
    } catch {
      // ignore parse failure
    }
    throw new ApiError(errorDetail, res.status, errorBody);
  }

  if (res.status === 204) {
    return {} as T;
  }
  return res.json();
}

export function formatXAF(amount: number | null | undefined): string {
  if (amount === null || amount === undefined) return "À négocier";
  return `${new Intl.NumberFormat("fr-FR").format(amount)} FCFA`;
}

export function absoluteMediaUrl(url: string | null | undefined): string | null {
  if (!url) return null;
  if (/^https?:\/\//i.test(url) || url.startsWith("data:") || url.startsWith("blob:")) {
    return url;
  }
  if (url.startsWith("/")) {
    const origin = API_BASE.replace(/\/api\/v\d+\/?$/, "");
    return `${origin}${url}`;
  }
  return url;
}
