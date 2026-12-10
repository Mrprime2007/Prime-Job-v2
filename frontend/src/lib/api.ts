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
    try {
      const errBody = await res.json();
      if (typeof errBody === "string") errorDetail = errBody;
      else if (errBody.detail) errorDetail = errBody.detail;
      else if (errBody.non_field_errors) errorDetail = errBody.non_field_errors.join(" ");
      else {
        const firstKey = Object.keys(errBody)[0];
        if (firstKey) {
          const val = errBody[firstKey];
          errorDetail = `${firstKey}: ${Array.isArray(val) ? val.join(", ") : String(val)}`;
        }
      }
    } catch {
      // ignore parse failure
    }
    throw new Error(errorDetail);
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
