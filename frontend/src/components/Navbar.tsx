"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Bell,
  Briefcase,
  ChevronRight,
  Compass,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquare,
  UserPlus,
  X,
} from "lucide-react";
import { useEffect, useState } from "react";
import { useAuth } from "@/context/AuthContext";
import { apiFetch } from "@/lib/api";
import { ThemeToggle } from "./ThemeToggle";
import { InstallAppButton } from "./InstallAppButton";

const ROLE_LABELS: Record<string, string> = {
  VISITEUR: "Visiteur",
  CANDIDAT: "Candidat",
  RECRUTEUR: "Recruteur",
  PRESTATAIRE: "Prestataire",
  ADMIN: "Administrateur",
};

export function Navbar() {
  const { user, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [unreadCount, setUnreadCount] = useState(0);
  const [unreadMessages, setUnreadMessages] = useState(0);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [elevated, setElevated] = useState(false);

  useEffect(() => {
    const onScroll = () => setElevated(window.scrollY > 6);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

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

  useEffect(() => {
    setMobileOpen(false);
  }, [pathname]);

  useEffect(() => {
    if (!mobileOpen) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setMobileOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [mobileOpen]);

  const workspaceHref =
    user?.role === "RECRUTEUR"
      ? "/espace/recruteur"
      : user?.role === "PRESTATAIRE"
      ? "/espace/prestataire"
      : user?.role === "ADMIN"
      ? "/espace/admin"
      : "/espace/candidat";

  const displayName = user?.first_name || user?.email?.split("@")[0] || "";
  const initial = (displayName || "P").charAt(0).toUpperCase();
  const roleLabel = ROLE_LABELS[user?.role ?? ""] ?? "Membre";

  const handleLogout = async () => {
    await logout();
    router.push("/");
  };

  const isActive = (href: string) => pathname === href || pathname.startsWith(`${href}/`);

  const mainLinks = [
    { href: "/opportunites", label: "Emplois & Stages", icon: Briefcase },
    { href: "/services", label: "Services Pro", icon: Compass },
  ];

  return (
    <header className={`navbar${elevated ? " is-elevated" : ""}`}>
      <div className="container navbar-inner">
        <Link href="/" className="brand" aria-label="Prime Job — accueil">
          <span className="brand-mark">
            <img src="/logo.png" alt="" className="brand-logo" />
          </span>
          <span className="brand-text">
            <span className="brand-name">Prime Job</span>
            <span className="brand-sub">Emploi · Stages · Services</span>
          </span>
        </Link>

        <nav className="nav-links" aria-label="Navigation principale">
          {mainLinks.map(({ href, label, icon: Icon }) => (
            <Link
              key={href}
              href={href}
              className={`nav-pill${isActive(href) ? " active" : ""}`}
              aria-current={isActive(href) ? "page" : undefined}
            >
              <Icon size={16} strokeWidth={2.1} />
              <span>{label}</span>
            </Link>
          ))}
          {user && (
            <>
              <Link
                href={workspaceHref}
                className={`nav-pill${isActive("/espace") ? " active" : ""}`}
                aria-current={isActive("/espace") ? "page" : undefined}
              >
                <LayoutDashboard size={16} strokeWidth={2.1} />
                <span>Mon espace</span>
              </Link>
              <Link
                href="/messages"
                className={`nav-pill${isActive("/messages") ? " active" : ""}`}
                aria-current={isActive("/messages") ? "page" : undefined}
              >
                <MessageSquare size={16} strokeWidth={2.1} />
                <span>Messages</span>
                {unreadMessages > 0 && <span className="nav-inline-badge">{unreadMessages}</span>}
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
              <Link
                href={workspaceHref}
                className="nav-icon-btn hide-mobile"
                title="Notifications"
                aria-label={`Notifications${unreadCount > 0 ? ` (${unreadCount})` : ""}`}
              >
                <Bell size={17} />
                {unreadCount > 0 && <span className="nav-dot">{unreadCount}</span>}
              </Link>
              <Link
                href="/messages"
                className="nav-icon-btn hide-mobile"
                title="Messagerie"
                aria-label={`Messagerie${unreadMessages > 0 ? ` (${unreadMessages})` : ""}`}
              >
                <MessageSquare size={17} />
                {unreadMessages > 0 && <span className="nav-dot">{unreadMessages}</span>}
              </Link>
              <Link href={workspaceHref} className="user-chip" title="Mon espace">
                <span className="user-avatar">{initial}</span>
                <span className="user-meta hide-mobile">
                  <strong>{displayName || "Mon espace"}</strong>
                  <small>{roleLabel}</small>
                </span>
              </Link>
              <button
                onClick={handleLogout}
                className="nav-icon-btn nav-logout hide-mobile"
                title="Déconnexion"
                aria-label="Déconnexion"
              >
                <LogOut size={17} />
              </button>
            </>
          ) : (
            <>
              <Link href="/connexion" className="btn btn-secondary btn-sm nav-login">
                Connexion
              </Link>
              <Link href="/inscription" className="btn btn-primary btn-sm nav-cta">
                <UserPlus size={15} />
                <span className="hide-mobile">Créer un compte</span>
              </Link>
            </>
          )}

          <button
            type="button"
            className={`nav-burger${mobileOpen ? " is-open" : ""}`}
            onClick={() => setMobileOpen(!mobileOpen)}
            aria-expanded={mobileOpen}
            aria-controls="primejob-mobile-menu"
            aria-label={mobileOpen ? "Fermer le menu" : "Ouvrir le menu"}
          >
            {mobileOpen ? <X size={18} /> : <Menu size={18} />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div className="mobile-menu" id="primejob-mobile-menu">
          <div className="container mobile-menu-inner">
            {user && (
              <div className="mobile-user">
                <span className="user-avatar">{initial}</span>
                <div className="mobile-user-meta">
                  <strong>{displayName || "Mon espace"}</strong>
                  <small>{roleLabel}</small>
                </div>
                <Link href={workspaceHref} className="mobile-user-link" onClick={() => setMobileOpen(false)}>
                  Ouvrir
                  <ChevronRight size={15} />
                </Link>
              </div>
            )}

            <nav className="mobile-nav" aria-label="Navigation mobile">
              {mainLinks.map(({ href, label, icon: Icon }) => (
                <Link
                  key={href}
                  href={href}
                  className={`mobile-link${isActive(href) ? " active" : ""}`}
                  onClick={() => setMobileOpen(false)}
                >
                  <Icon size={17} />
                  <span>{label}</span>
                  <ChevronRight size={15} className="mobile-link-chevron" />
                </Link>
              ))}
              {user && (
                <Link
                  href={workspaceHref}
                  className={`mobile-link${isActive("/espace") ? " active" : ""}`}
                  onClick={() => setMobileOpen(false)}
                >
                  <LayoutDashboard size={17} />
                  <span>Mon espace</span>
                  <ChevronRight size={15} className="mobile-link-chevron" />
                </Link>
              )}
              {user && (
                <Link
                  href="/messages"
                  className={`mobile-link${isActive("/messages") ? " active" : ""}`}
                  onClick={() => setMobileOpen(false)}
                >
                  <MessageSquare size={17} />
                  <span>Messages</span>
                  {unreadMessages > 0 && <span className="nav-inline-badge">{unreadMessages}</span>}
                  <ChevronRight size={15} className="mobile-link-chevron" />
                </Link>
              )}
            </nav>

            <div className="mobile-actions">
              <InstallAppButton />
              {user ? (
                <button
                  type="button"
                  onClick={() => {
                    setMobileOpen(false);
                    handleLogout();
                  }}
                  className="btn btn-secondary btn-sm mobile-logout"
                >
                  <LogOut size={15} />
                  Se déconnecter
                </button>
              ) : (
                <div className="mobile-auth">
                  <Link href="/connexion" className="btn btn-secondary btn-sm" onClick={() => setMobileOpen(false)}>
                    Connexion
                  </Link>
                  <Link href="/inscription" className="btn btn-primary btn-sm" onClick={() => setMobileOpen(false)}>
                    <UserPlus size={15} />
                    Créer un compte
                  </Link>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </header>
  );
}
