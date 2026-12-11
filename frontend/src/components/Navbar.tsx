"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Bell, LogOut, Menu, MessageSquare, Sparkles, User as UserIcon, X } from "lucide-react";
import { useEffect, useState } from "react";
import { useAuth } from "@/context/AuthContext";
import { apiFetch } from "@/lib/api";
import { ThemeToggle } from "./ThemeToggle";
import { InstallAppButton } from "./InstallAppButton";

export function Navbar() {
  const { user, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [unreadCount, setUnreadCount] = useState(0);
  const [unreadMessages, setUnreadMessages] = useState(0);
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    if (!user) {
      setUnreadCount(0);
      setUnreadMessages(0);
      return;
    }
    apiFetch<{ unread_count: number }>("/notifications/unread_count/")
      .then((res) => setUnreadCount(res.unread_count))
      .catch(() => {});
    apiFetch<{ unread_count: number }>("/messaging/conversations/unread_count/")
      .then((res) => setUnreadMessages(res.unread_count))
      .catch(() => {});
  }, [user, pathname]);

  const workspaceHref =
    user?.role === "RECRUTEUR"
      ? "/espace/recruteur"
      : user?.role === "PRESTATAIRE"
      ? "/espace/prestataire"
      : user?.role === "ADMIN"
      ? "/espace/admin"
      : "/espace/candidat";

  const handleLogout = async () => {
    await logout();
    router.push("/");
  };

  return (
    <header className="navbar">
      <div className="container navbar-inner">
        <Link href="/" className="brand">
          <img src="/logo.png" alt="" className="brand-logo" />
          <span>Prime Job</span>
        </Link>

        <nav className="nav-links">
          <Link href="/opportunites" className={pathname.startsWith("/opportunites") ? "active" : ""}>
            Emplois & Stages
          </Link>
          <Link href="/services" className={pathname.startsWith("/services") ? "active" : ""}>
            Services Pro
          </Link>
          {user && (
            <>
              <Link href={workspaceHref} className={pathname.startsWith("/espace") ? "active" : ""}>
                Mon Espace
              </Link>
              <Link href="/messages" className={pathname.startsWith("/messages") ? "active" : ""}>
                Messages
              </Link>
            </>
          )}
        </nav>

        <div className="nav-actions">
          <ThemeToggle />
          <div className="hide-mobile">
            <InstallAppButton compact />
          </div>
          {user ? (
            <>
              <Link href={workspaceHref} className="btn btn-secondary btn-sm" title="Notifications">
                <Bell size={15} />
                {unreadCount > 0 && (
                  <span className="badge badge-blue" style={{ padding: "0.05rem 0.4rem" }}>
                    {unreadCount}
                  </span>
                )}
              </Link>
              <Link href="/messages" className="btn btn-secondary btn-sm" title="Messagerie">
                <MessageSquare size={15} />
                {unreadMessages > 0 && (
                  <span className="badge badge-blue" style={{ padding: "0.05rem 0.4rem" }}>
                    {unreadMessages}
                  </span>
                )}
              </Link>
              <Link href={workspaceHref} className="btn btn-primary btn-sm">
                <UserIcon size={15} />
                <span className="hide-mobile">{user.first_name || user.role}</span>
              </Link>
              <button onClick={handleLogout} className="btn btn-secondary btn-sm" title="Déconnexion">
                <LogOut size={15} />
              </button>
            </>
          ) : (
            <>
              <Link href="/connexion" className="btn btn-secondary btn-sm">
                Connexion
              </Link>
              <Link href="/inscription" className="btn btn-primary btn-sm">
                <Sparkles size={15} />
                <span className="hide-mobile">Créer un compte</span>
              </Link>
            </>
          )}
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => setMobileOpen(!mobileOpen)}
            aria-label="Menu mobile"
          >
            {mobileOpen ? <X size={16} /> : <Menu size={16} />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div
          className="container"
          style={{
            paddingBottom: "1rem",
            display: "flex",
            flexDirection: "column",
            gap: "0.6rem",
            borderTop: "1px solid var(--border)",
            paddingTop: "0.75rem",
          }}
        >
          <Link href="/opportunites" onClick={() => setMobileOpen(false)}>Emplois & Stages</Link>
          <Link href="/services" onClick={() => setMobileOpen(false)}>Services Pro</Link>
          {user && <Link href={workspaceHref} onClick={() => setMobileOpen(false)}>Mon Espace</Link>}
          {user && (
            <Link href="/messages" onClick={() => setMobileOpen(false)}>
              Messages{unreadMessages > 0 ? ` (${unreadMessages})` : ""}
            </Link>
          )}
          <InstallAppButton />
        </div>
      )}
    </header>
  );
}
