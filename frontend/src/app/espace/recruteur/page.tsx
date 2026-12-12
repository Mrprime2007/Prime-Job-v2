"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { Bell, MessageSquare } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { apiFetch } from "@/lib/api";
import { MessagingWorkspace } from "@/components/messaging/MessagingWorkspace";
import { NotificationList } from "@/components/notifications/NotificationList";
import { ApplicationItem, CompanyProfile, Opportunity, PaginatedResponse } from "@/types";

export default function RecruiterWorkspacePage() {
  const { user, loading: authLoading } = useAuth();
  const [tab, setTab] = useState<"apps" | "offers" | "publish" | "company" | "notifs" | "messages">("apps");
  const [applications, setApplications] = useState<ApplicationItem[]>([]);
  const [unreadNotifications, setUnreadNotifications] = useState(0);
  const [offers, setOffers] = useState<Opportunity[]>([]);
  const [company, setCompany] = useState<CompanyProfile | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const [newOffer, setNewOffer] = useState({
    opportunity_type: "EMPLOI",
    title: "",
    domain: "Informatique & Logiciel",
    description: "",
    missions: "",
    location_city: "Douala",
    work_mode: "presentiel",
    contract_type: "CDI",
    internship_type: "academique",
    duration_months: 4,
    experience_level: "junior",
    min_experience_years: 1,
    skills: "Python, Django",
  });

  const loadData = async () => {
    try {
      const [appsRes, offersRes, compRes] = await Promise.all([
        apiFetch<PaginatedResponse<ApplicationItem>>("/applications/?ordering=-match_score"),
        apiFetch<PaginatedResponse<Opportunity>>("/opportunities/?mine=true"),
        apiFetch<CompanyProfile>("/auth/profile/company/"),
      ]);
      setApplications(appsRes.results);
      setOffers(offersRes.results);
      setCompany(compRes);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    if (user?.role === "RECRUTEUR") {
      loadData();
      apiFetch<{ unread_count: number }>("/notifications/unread_count/")
        .then((res) => setUnreadNotifications(res.unread_count))
        .catch(() => {});
    }
  }, [user]);

  const handleUpdateAppStatus = async (appId: number, status: string) => {
    try {
      const updated = await apiFetch<ApplicationItem>(`/applications/${appId}/update_status/`, {
        method: "PATCH",
        body: JSON.stringify({ status, comment: `Statut mis à jour vers ${status}` }),
      });
      setApplications((prev) => prev.map((a) => (a.id === appId ? updated : a)));
      setMessage("Statut de candidature mis à jour.");
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Erreur.");
    }
  };

  const handlePublishOffer = async (e: FormEvent) => {
    e.preventDefault();
    setMessage(null);
    try {
      await apiFetch("/opportunities/", {
        method: "POST",
        body: JSON.stringify({
          ...newOffer,
          skill_names: newOffer.skills.split(",").map((s) => s.trim()).filter(Boolean),
        }),
      });
      setMessage("Opportunité publiée avec succès !");
      setTab("offers");
      loadData();
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Erreur.");
    }
  };

  const handleOfferStatus = async (slug: string, status: string) => {
    await apiFetch(`/opportunities/${slug}/change_status/`, {
      method: "POST",
      body: JSON.stringify({ status }),
    });
    loadData();
  };

  const handleSaveCompany = async (e: FormEvent) => {
    e.preventDefault();
    if (!company) return;
    const updated = await apiFetch<CompanyProfile>("/auth/profile/company/", {
      method: "PATCH",
      body: JSON.stringify({
        name: company.name,
        sector: company.sector,
        city: company.city,
        website: company.website,
        description: company.description,
      }),
    });
    setCompany(updated);
    setMessage("Page entreprise enregistrée.");
  };

  if (authLoading) return <div className="container" style={{ paddingTop: "2rem" }}>Chargement...</div>;
  if (!user || user.role !== "RECRUTEUR") {
    return (
      <div className="container" style={{ paddingTop: "2rem" }}>
        <div className="card">
          Espace réservé aux entreprises et recruteurs.{" "}
          <Link href="/connexion" style={{ color: "var(--primary)" }}>Se connecter</Link>
        </div>
      </div>
    );
  }

  return (
    <div className="container" style={{ paddingTop: "2rem" }}>
      <h1 style={{ fontSize: "1.7rem", fontWeight: 800 }}>
        Espace Recruteur — {company?.name || user.full_name}
      </h1>
      <p style={{ color: "var(--text-muted)", marginBottom: "1.25rem" }}>
        Publiez vos offres, triez les candidatures par compatibilité PrimeMatch et suivez votre processus.
      </p>

      <div className="tabs">
        <button className={`tab-btn ${tab === "apps" ? "active" : ""}`} onClick={() => setTab("apps")}>
          Candidatures reçues ({applications.length})
        </button>
        <button className={`tab-btn ${tab === "offers" ? "active" : ""}`} onClick={() => setTab("offers")}>
          Mes offres ({offers.length})
        </button>
        <button className={`tab-btn ${tab === "publish" ? "active" : ""}`} onClick={() => setTab("publish")}>
          + Publier une offre / stage
        </button>
        <button className={`tab-btn ${tab === "company" ? "active" : ""}`} onClick={() => setTab("company")}>
          Page Entreprise
        </button>
        <button className={`tab-btn ${tab === "notifs" ? "active" : ""}`} onClick={() => setTab("notifs")}>
          <Bell size={14} /> Notifications ({unreadNotifications})
        </button>
        <button className={`tab-btn ${tab === "messages" ? "active" : ""}`} onClick={() => setTab("messages")}>
          <MessageSquare size={14} /> Messagerie
        </button>
      </div>

      {message && (
        <div className="card" style={{ marginBottom: "1rem", background: "var(--accent-soft)" }}>
          {message}
        </div>
      )}

      {tab === "apps" && (
        <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          {applications.map((app) => (
            <div key={app.id} className="card">
              <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.75rem" }}>
                <div>
                  <h3 style={{ fontWeight: 700 }}>{app.candidate_detail.full_name}</h3>
                  <div style={{ fontSize: "0.88rem", color: "var(--text-muted)" }}>
                    Poste : <strong>{app.opportunity_detail.title}</strong> • {app.candidate_detail.email}
                  </div>
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: "0.65rem" }}>
                  <span className="badge badge-amber">PrimeMatch {app.match_score}%</span>
                  <select
                    className="select"
                    style={{ width: "auto" }}
                    value={app.status}
                    onChange={(e) => handleUpdateAppStatus(app.id, e.target.value)}
                  >
                    <option value="en_attente">En attente</option>
                    <option value="en_cours_examen">En cours d&apos;examen</option>
                    <option value="preselectionnee">Présélectionnée</option>
                    <option value="retenue">Retenue</option>
                    <option value="rejetee">Rejetée</option>
                  </select>
                  <Link
                    href={`/messages?participant=${
                      app.candidate_detail.id
                    }&name=${encodeURIComponent(app.candidate_detail.full_name)}`}
                    className="btn btn-secondary btn-sm"
                  >
                    <MessageSquare size={14} /> Contacter
                  </Link>
                </div>
              </div>
              {app.cover_letter && (
                <p style={{ marginTop: "0.65rem", fontSize: "0.9rem", color: "var(--text-muted)" }}>
                  {app.cover_letter}
                </p>
              )}
            </div>
          ))}
        </div>
      )}

      {tab === "offers" && (
        <div className="grid grid-2">
          {offers.map((opp) => (
            <div key={opp.id} className="card">
              <div style={{ display: "flex", justifyContent: "space-between" }}>
                <span className="badge badge-blue">{opp.opportunity_type}</span>
                <span className="badge badge-gray">{opp.status}</span>
              </div>
              <h3 style={{ marginTop: "0.6rem", fontWeight: 700 }}>{opp.title}</h3>
              <p style={{ fontSize: "0.86rem", color: "var(--text-muted)" }}>
                {opp.location_city} • {opp.applications_count} candidature(s) • {opp.views_count} vue(s)
              </p>
              <div style={{ display: "flex", gap: "0.5rem", marginTop: "0.9rem" }}>
                <button className="btn btn-secondary btn-sm" onClick={() => handleOfferStatus(opp.slug, "publiee")}>
                  Publier
                </button>
                <button className="btn btn-secondary btn-sm" onClick={() => handleOfferStatus(opp.slug, "cloturee")}>
                  Clôturer
                </button>
                <button className="btn btn-secondary btn-sm" onClick={() => handleOfferStatus(opp.slug, "archivee")}>
                  Archiver
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === "publish" && (
        <form onSubmit={handlePublishOffer} className="card" style={{ maxWidth: "740px", display: "flex", flexDirection: "column", gap: "0.9rem" }}>
          <div className="grid grid-2">
            <div>
              <label className="label">Type</label>
              <select
                className="select"
                value={newOffer.opportunity_type}
                onChange={(e) => setNewOffer({ ...newOffer, opportunity_type: e.target.value })}
              >
                <option value="EMPLOI">Offre d&apos;emploi</option>
                <option value="STAGE">Stage</option>
              </select>
            </div>
            <div>
              <label className="label">Domaine</label>
              <input
                className="input"
                required
                value={newOffer.domain}
                onChange={(e) => setNewOffer({ ...newOffer, domain: e.target.value })}
              />
            </div>
          </div>
          <div>
            <label className="label">Intitulé du poste / stage</label>
            <input
              className="input"
              required
              value={newOffer.title}
              onChange={(e) => setNewOffer({ ...newOffer, title: e.target.value })}
            />
          </div>
          <div className="grid grid-3">
            <div>
              <label className="label">Ville</label>
              <input
                className="input"
                value={newOffer.location_city}
                onChange={(e) => setNewOffer({ ...newOffer, location_city: e.target.value })}
              />
            </div>
            <div>
              <label className="label">Niveau d&apos;expérience</label>
              <select
                className="select"
                value={newOffer.experience_level}
                onChange={(e) => setNewOffer({ ...newOffer, experience_level: e.target.value })}
              >
                <option value="sans_experience">Sans expérience</option>
                <option value="junior">Junior</option>
                <option value="intermediaire">Intermédiaire</option>
                <option value="senior">Senior</option>
              </select>
            </div>
            <div>
              <label className="label">
                {newOffer.opportunity_type === "STAGE" ? "Type de stage" : "Contrat"}
              </label>
              {newOffer.opportunity_type === "STAGE" ? (
                <select
                  className="select"
                  value={newOffer.internship_type}
                  onChange={(e) => setNewOffer({ ...newOffer, internship_type: e.target.value })}
                >
                  <option value="academique">Académique</option>
                  <option value="professionnel">Professionnel</option>
                  <option value="preprofessionnel">Préprofessionnel</option>
                </select>
              ) : (
                <select
                  className="select"
                  value={newOffer.contract_type}
                  onChange={(e) => setNewOffer({ ...newOffer, contract_type: e.target.value })}
                >
                  <option value="CDI">CDI</option>
                  <option value="CDD">CDD</option>
                  <option value="FREELANCE">Freelance</option>
                  <option value="TEMPS_PARTIEL">Temps partiel</option>
                </select>
              )}
            </div>
          </div>
          <div>
            <label className="label">Compétences requises (virgules)</label>
            <input
              className="input"
              value={newOffer.skills}
              onChange={(e) => setNewOffer({ ...newOffer, skills: e.target.value })}
            />
          </div>
          <div>
            <label className="label">Description détaillée</label>
            <textarea
              className="textarea"
              rows={4}
              required
              value={newOffer.description}
              onChange={(e) => setNewOffer({ ...newOffer, description: e.target.value })}
            />
          </div>
          <button type="submit" className="btn btn-primary" style={{ alignSelf: "flex-start" }}>
            Publier l&apos;opportunité
          </button>
        </form>
      )}

      {tab === "company" && company && (
        <form onSubmit={handleSaveCompany} className="card" style={{ maxWidth: "700px", display: "flex", flexDirection: "column", gap: "0.9rem" }}>
          <div>
            <label className="label">Nom de l&apos;entreprise</label>
            <input className="input" value={company.name} onChange={(e) => setCompany({ ...company, name: e.target.value })} />
          </div>
          <div className="grid grid-2">
            <div>
              <label className="label">Secteur</label>
              <input className="input" value={company.sector} onChange={(e) => setCompany({ ...company, sector: e.target.value })} />
            </div>
            <div>
              <label className="label">Ville</label>
              <input className="input" value={company.city} onChange={(e) => setCompany({ ...company, city: e.target.value })} />
            </div>
          </div>
          <div>
            <label className="label">Description</label>
            <textarea className="textarea" rows={4} value={company.description} onChange={(e) => setCompany({ ...company, description: e.target.value })} />
          </div>
          <button type="submit" className="btn btn-primary" style={{ alignSelf: "flex-start" }}>
            Enregistrer la page entreprise
          </button>
        </form>
      )}

      {tab === "notifs" && (
        <NotificationList
          onUnreadChange={setUnreadNotifications}
          emptyLabel="Aucune notification : les nouvelles candidatures apparaîtront ici."
        />
      )}

      {tab === "messages" && <MessagingWorkspace />}
    </div>
  );
}
