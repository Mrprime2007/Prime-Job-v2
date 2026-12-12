"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { Bell, CheckCheck, RefreshCw } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { NotificationItem, PaginatedResponse } from "@/types";

type NotificationListProps = {
  onUnreadChange?: (count: number) => void;
  emptyLabel?: string;
};

export function NotificationList({ onUnreadChange, emptyLabel }: NotificationListProps) {
  const router = useRouter();
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch<PaginatedResponse<NotificationItem>>("/notifications/");
      setItems(res.results);
      onUnreadChange?.(res.results.filter((n) => !n.is_read).length);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Impossible de charger les notifications.");
    } finally {
      setLoading(false);
    }
  }, [onUnreadChange]);

  useEffect(() => {
    load();
  }, [load]);

  const markAllRead = async () => {
    try {
      await apiFetch("/notifications/mark_all_read/", { method: "POST" });
      setItems((prev) => prev.map((n) => ({ ...n, is_read: true })));
      onUnreadChange?.(0);
    } catch {
      // silencieux : l'état visuel reste inchangé
    }
  };

  const markRead = async (notification: NotificationItem) => {
    if (notification.is_read) return;
    try {
      await apiFetch(`/notifications/${notification.id}/mark_read/`, { method: "POST" });
      setItems((prev) =>
        prev.map((n) => (n.id === notification.id ? { ...n, is_read: true } : n))
      );
      onUnreadChange?.(items.filter((n) => !n.is_read && n.id !== notification.id).length);
    } catch {
      // on laisse la navigation se faire même si le marquage échoue
    }
  };

  const openNotification = (notification: NotificationItem) => {
    markRead(notification);
    if (notification.link) {
      router.push(notification.link);
    }
  };

  if (loading) {
    return (
      <div className="card notification-state">
        <RefreshCw size={18} className="spin" /> Chargement des notifications…
      </div>
    );
  }

  if (error) {
    return (
      <div className="card notification-state notification-error">
        <p>{error}</p>
        <button type="button" className="btn btn-secondary btn-sm" onClick={load}>
          <RefreshCw size={14} /> Réessayer
        </button>
      </div>
    );
  }

  return (
    <div className="notification-list">
      <div className="notification-toolbar">
        <span>{items.filter((n) => !n.is_read).length} non lue(s)</span>
        <button
          type="button"
          onClick={markAllRead}
          className="btn btn-secondary btn-sm"
          disabled={!items.some((n) => !n.is_read)}
        >
          <CheckCheck size={14} /> Tout marquer comme lu
        </button>
      </div>

      {items.length === 0 ? (
        <div className="card notification-state">
          <Bell size={20} />
          <p>{emptyLabel || "Aucune notification pour le moment."}</p>
        </div>
      ) : (
        items.map((n) => {
          const content = (
            <>
              <div className="notification-card-head">
                <span className="notification-type">{n.notification_type.replaceAll("_", " ")}</span>
                {!n.is_read && <span className="notification-dot" aria-label="Non lue" />}
              </div>
              <div className="notification-title">{n.title}</div>
              <p className="notification-message">{n.message}</p>
              {n.link && <span className="notification-link">Ouvrir →</span>}
            </>
          );

          if (!n.link) {
            return (
              <div key={n.id} className={`card notification-card ${n.is_read ? "" : "is-unread"}`}>
                {content}
              </div>
            );
          }

          return (
            <Link
              key={n.id}
              href={n.link}
              onClick={() => markRead(n)}
              className={`card notification-card ${n.is_read ? "" : "is-unread"}`}
            >
              {content}
            </Link>
          );
        })
      )}
    </div>
  );
}
