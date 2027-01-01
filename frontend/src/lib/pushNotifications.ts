"use client";

import { apiFetch } from "@/lib/api";
import { firebaseConfig, firebaseVapidKey } from "@/lib/firebaseConfig";

export type PushSetupResult =
  | { ok: true; token: string }
  | { ok: false; reason: string };

function hasFirebaseConfig() {
  return Boolean(
    firebaseConfig.apiKey &&
      firebaseConfig.projectId &&
      firebaseConfig.messagingSenderId &&
      firebaseConfig.appId
  );
}

function detectPlatform(): "web" | "android" | "ios" {
  if (typeof navigator === "undefined") return "web";
  const ua = navigator.userAgent || "";
  if (/android/i.test(ua)) return "android";
  if (/iPad|iPhone|iPod/i.test(ua)) return "ios";
  return "web";
}

function urlBase64ToUint8Array(base64String: string) {
  const padding = "=".repeat((4 - (base64String.length % 4)) % 4);
  const base64 = (base64String + padding).replace(/-/g, "+").replace(/_/g, "/");
  const raw = atob(base64);
  const out = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i += 1) out[i] = raw.charCodeAt(i);
  return out;
}

async function getOrCreateSwRegistration() {
  if (!("serviceWorker" in navigator)) return null;
  const existing = await navigator.serviceWorker.getRegistration("/");
  if (existing) return existing;
  return navigator.serviceWorker.register("/sw.js", { scope: "/" });
}

async function ensureFcmSubscription(reg: ServiceWorkerRegistration): Promise<void> {
  try {
    const existing = await reg.pushManager.getSubscription();
    if (existing || !firebaseVapidKey) return;
    await reg.pushManager.subscribe({
      userVisibleOnly: true,
      applicationServerKey: urlBase64ToUint8Array(firebaseVapidKey),
    });
  } catch {
    // Best-effort; getToken() may still work.
  }
}

export async function setupPushNotifications(): Promise<PushSetupResult> {
  if (typeof window === "undefined") return { ok: false, reason: "unsupported" };
  if (!("Notification" in window) || !("serviceWorker" in navigator)) {
    return { ok: false, reason: "unsupported" };
  }
  if (!hasFirebaseConfig() || !firebaseVapidKey) {
    return { ok: false, reason: "missing-config" };
  }

  const permission =
    Notification.permission === "default"
      ? await Notification.requestPermission()
      : Notification.permission;
  if (permission !== "granted") return { ok: false, reason: "denied" };

  const reg = await getOrCreateSwRegistration();
  if (!reg) return { ok: false, reason: "sw-unavailable" };
  await ensureFcmSubscription(reg);

  const [{ initializeApp, getApps }, { getMessaging, getToken, deleteToken }] = await Promise.all([
    import("firebase/app"),
    import("firebase/messaging"),
  ]);

  const app = getApps().length ? getApps()[0] : initializeApp(firebaseConfig);
  const messaging = getMessaging(app);

  let token = "";
  try {
    token = await getToken(messaging, { vapidKey: firebaseVapidKey, serviceWorkerRegistration: reg });
  } catch {
    // Stale token/SW can break getToken; retry once.
    try { await deleteToken(messaging); } catch { /* noop */ }
    token = await getToken(messaging, { vapidKey: firebaseVapidKey, serviceWorkerRegistration: reg });
  }
  if (!token) return { ok: false, reason: "no-token" };

  await apiFetch("/notifications/devices/register/", {
    method: "POST",
    body: JSON.stringify({
      token,
      platform: detectPlatform(),
      device_info: {
        user_agent: navigator.userAgent || "",
        language: navigator.language || "",
      },
    }),
  });

  return { ok: true, token };
}

export async function unregisterPushNotifications(): Promise<void> {
  if (typeof window === "undefined" || !("serviceWorker" in navigator)) return;
  try {
    const reg = await navigator.serviceWorker.getRegistration("/");
    if (!reg || !firebaseVapidKey || !hasFirebaseConfig()) return;
    const [{ initializeApp, getApps }, { getMessaging, getToken, deleteToken }] = await Promise.all([
      import("firebase/app"),
      import("firebase/messaging"),
    ]);
    const app = getApps().length ? getApps()[0] : initializeApp(firebaseConfig);
    const messaging = getMessaging(app);
    const token = await getToken(messaging, { vapidKey: firebaseVapidKey, serviceWorkerRegistration: reg }).catch(() => "");
    if (token) {
      await apiFetch("/notifications/devices/unregister/", { method: "POST", body: JSON.stringify({ token }) }).catch(() => {});
      await deleteToken(messaging).catch(() => {});
    }
  } catch {
    // best-effort
  }
}
