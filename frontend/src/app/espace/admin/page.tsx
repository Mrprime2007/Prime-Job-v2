"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useAuth } from "@/context/AuthContext";
import { apiFetch } from "@/lib/api";
import { CompanyProfile, PaginatedResponse, User } from "@/types";

interface AdminStats {
  users_total: number;
  companies_total: number;
  companies_verified: number;
  opportunities_published: number;
  applications_total: number;
  services_active: number;
  open_reports: number;
}

interface ReportItem {
  id: number;
  reporter_email: string;
  target_type: string;
  target_id: number;
  reason: string;
  status: string;
  created_at: string;
}

export default function AdminWorkspacePage() {
  const { user, loading: authLoading } = useAuth();
  const [stats, setStats] = useState<AdminStats | null>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [companies, setCompanies] = useState<CompanyProfile[]>([]);
  const [reports, setReports] = useState<ReportItem[]>([]);

  const loadAll = async () => {
    try {
      const [s, u, c, r] = await Promise.all([
        apiFetch<AdminStats>("/moderation/stats/"),
        apiFetch<User[]>("/moderation/users/"),
        apiFetch<PaginatedResponse<CompanyProfile>>("/auth/companies/"),
        apiFetch<PaginatedResponse<ReportItem>>("/moderation/reports/"),
      ]);
      setStats(s);
      setUsers(u);
      setCompanies(c.results);
      setReports(r.results);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    if (user?.role === "ADMIN") loadAll();
  }, [user]);

  const toggleUser = async (id: number) => {
    await apiFetch(`/moderation/users/${id}/toggle-active/`, { method: "POST" });
    loadAll();
  };

  const toggleVerifyCompany = async (id: number) => {
    await apiFetch(`/moderation/companies/${id}/verify/`, { method: "POST" });
    loadAll();
  };

  const resolveReport = async (id: number, status: "resolu" | "rejete") => {
    await apiFetch(`/moderation/reports/${id}/resolve/`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
    loadAll();
  };

  if (authLoading) return <div className="container" style={{ paddingTop: "2rem" }}>Chargement...</div>;
  if (!user || user.role !== "ADMIN") {
    return (
      <div className="container" style={{ paddingTop: "2rem" }}>
        <div className="card">
          Accès administrateur requis. <Link href="/connexion" style={{ color: "var(--primary)" }}>Se connecter</Link>
        </div>
      </div>
    );
  }

  return (
    <div className="container" style={{ paddingTop: "2rem" }}>
      <h1 style={{ fontSize: "1.7rem", fontWeight: 800, marginBottom: "1.25rem" }}>
        Supervision & Administration
      </h1>

      {stats && (
        <div className="grid grid-4" style={{ marginBottom: "1.75rem" }}>
          <div className="card"><div style={{ fontSize: "0.84rem", color: "var(--text-muted)" }}>Utilisateurs</div><div style={{ fontSize: "1.6rem", fontWeight: 800 }}>{stats.users_total}</div></div>
          <div className="card"><div style={{ fontSize: "0.84rem", color: "var(--text-muted)" }}>Offres publiées</div><div style={{ fontSize: "1.6rem", fontWeight: 800 }}>{stats.opportunities_published}</div></div>
          <div className="card"><div style={{ fontSize: "0.84rem", color: "var(--text-muted)" }}>Candidatures</div><div style={{ fontSize: "1.6rem", fontWeight: 800 }}>{stats.applications_total}</div></div>
          <div className="card"><div style={{ fontSize: "0.84rem", color: "var(--text-muted)" }}>Signalements ouverts</div><div style={{ fontSize: "1.6rem", fontWeight: 800 }}>{stats.open_reports}</div></div>
        </div>
      )}

      <div className="grid grid-2" style={{ alignItems: "start" }}>
        <div className="card">
          <h2 style={{ fontSize: "1.12rem", fontWeight: 700, marginBottom: "0.85rem" }}>
            Vérification des entreprises
          </h2>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.6rem" }}>
            {companies.map((c) => (
              <div key={c.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", paddingBottom: "0.5rem", borderBottom: "1px solid var(--border)" }}>
                <div>
                  <strong>{c.name}</strong> ({c.city})
                  <div>
                    <span className={`badge ${c.is_verified ? "badge-green" : "badge-amber"}`}>
                      {c.is_verified ? "Vérifiée" : "En attente"}
                    </span>
                  </div>
                </div>
                <button className="btn btn-secondary btn-sm" onClick={() => toggleVerifyCompany(c.id)}>
                  {c.is_verified ? "Retirer badge" : "Vérifier"}
                </button>
              </div>
            ))}
          </div>
        </div>

        <div className="card">
          <h2 style={{ fontSize: "1.12rem", fontWeight: 700, marginBottom: "0.85rem" }}>
            Comptes utilisateurs
          </h2>
          <div style={{ display: "flex", flexDirection: "column", gap: "0.6rem" }}>
            {users.slice(0, 12).map((u) => (
              <div key={u.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", paddingBottom: "0.5rem", borderBottom: "1px solid var(--border)" }}>
                <div>
                  <strong>{u.full_name}</strong> <span className="badge badge-blue">{u.role}</span>
                  <div style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>{u.email}</div>
                </div>
                <button className="btn btn-secondary btn-sm" onClick={() => toggleUser(u.id)}>
                  {u.is_active ? "Désactiver" : "Activer"}
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="card" style={{ marginTop: "1.5rem" }}>
        <h2 style={{ fontSize: "1.12rem", fontWeight: 700, marginBottom: "0.85rem" }}>
          Signalements ({reports.length})
        </h2>
        {reports.length === 0 ? (
          <p style={{ color: "var(--text-muted)" }}>Aucun signalement à traiter.</p>
        ) : (
          reports.map((r) => (
            <div key={r.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "0.6rem 0", borderBottom: "1px solid var(--border)" }}>
              <div>
                <strong>[{r.target_type} #{r.target_id}]</strong> {r.reason} — <span className="badge badge-gray">{r.status}</span>
              </div>
              <div style={{ display: "flex", gap: "0.4rem" }}>
                <button className="btn btn-accent btn-sm" onClick={() => resolveReport(r.id, "resolu")}>Résoudre</button>
                <button className="btn btn-secondary btn-sm" onClick={() => resolveReport(r.id, "rejete")}>Rejeter</button>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
