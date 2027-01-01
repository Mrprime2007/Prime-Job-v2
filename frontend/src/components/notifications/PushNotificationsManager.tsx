"use client";

import { useEffect } from "react";
import { useAuth } from "@/context/AuthContext";
import { setupPushNotifications } from "@/lib/pushNotifications";

export function PushNotificationsManager() {
  const { user } = useAuth();

  useEffect(() => {
    if (!user || typeof window === "undefined") return;
    const prefs = ((user as any).notification_settings || {}) as Record<string, unknown>;
    if (prefs.push_enabled === false) return;
    // Auto-enregistrement silencieux uniquement si la permission est déjà accordée.
    // Sinon, l'utilisateur active depuis Paramètres (évite un prompt intrusif au login).
    if (!("Notification" in window)) return;
    if (Notification.permission !== "granted") return;

    const t = window.setTimeout(() => {
      setupPushNotifications().catch(() => {
        // best-effort
      });
    }, 1500);

    return () => window.clearTimeout(t);
  }, [user]);

  return null;
}
