"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { Bell, MessageSquare } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { apiFetch, formatXAF } from "@/lib/api";
import { MessagingWorkspace } from "@/components/messaging/MessagingWorkspace";
import { NotificationList } from "@/components/notifications/NotificationList";
import { PaginatedResponse, ProviderProfile, ServiceOffering, ServiceRequestItem } from "@/types";

export default function ProviderWorkspacePage() {
  const { user, loading: authLoading } = useAuth();
  const [tab, setTab] = useState<"requests" | "services" | "publish" | "profile" | "notifs" | "messages">(
    "requests"
  );
  const [requests, setRequests] = useState<ServiceRequestItem[]>([]);
  const [unreadNotifications, setUnreadNotifications] = useState(0);
  const [services, setServices] = useState<ServiceOffering[]>([]);
  const [profile, setProfile] = useState<ProviderProfile | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const [newService, setNewService] = useState({
    title: "",
    domain: "Développement Web",
    description: "",
    realization_conditions: "",
    pricing_type: "forfait",
    price_xaf: "100000",
    city: "Yaoundé",
    skills: "React, Figma",
  });

  const loadData = async () => {
    try {
      const [reqRes, srvRes, profRes] = await Promise.all([
        apiFetch<PaginatedResponse<ServiceRequestItem>>("/services/requests/"),
        apiFetch<PaginatedResponse<ServiceOffering>>("/services/?mine=true"),
        apiFetch<ProviderProfile>("/auth/profile/provider/"),
      ]);
      setRequests(reqRes.results);
      setServices(srvRes.results);
      setProfile(profRes);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    if (user?.role === "PRESTATAIRE") {
      loadData();
      apiFetch<{ unread_count: number }>("/notifications/unread_count/")
        .then((res) => setUnreadNotifications(res.unread_count))
        .catch(() => {});
    }
  }, [user]);

  const handleRequestStatus = async (reqId: number, status: string) => {
    const updated = await apiFetch<ServiceRequestItem>(`/services/requests/${reqId}/update_status/`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
    setRequests((prev) => prev.map((r) => (r.id === reqId ? updated : r)));
    setMessage("Statut de la demande mis à jour.");
  };

  const handlePublishService = async (e: FormEvent) => {
    e.preventDefault();
    await apiFetch("/services/", {
      method: "POST",
      body: JSON.stringify({
        title: newService.title,
        domain: newService.domain,
        description: newService.description,
        realization_conditions: newService.realization_conditions,
        pricing_type: newService.pricing_type,
        price_xaf: newService.price_xaf ? Number(newService.price_xaf) : null,
        city: newService.city,
        skill_names: newService.skills.split(",").map((s) => s.trim()).filter(Boolean),
      }),
    });
    setMessage("Prestation publiée !");
    setTab("services");
    loadData();
  };

  if (authLoading) return <div className="container" style={{ paddingTop: "2rem" }}>Chargement...</div>;
  if (!user || user.role !== "PRESTATAIRE") {
    return (
      <div className="container" style={{ paddingTop: "2rem" }}>
        <div className="card">
          Espace réservé aux prestataires. <Link href="/connexion" style={{ color: "var(--primary)" }}>Se connecter</Link>
        </div>
      </div>
    );
  }

  return (
    <div className="container" style={{ paddingTop: "2rem" }}>
      <h1 style={{ fontSize: "1.7rem", fontWeight: 800 }}>
        Espace Prestataire — {profile?.business_name || user.full_name}
      </h1>
      <p style={{ color: "var(--text-muted)", marginBottom: "1.25rem" }}>
        Publiez vos prestations et gérez vos demandes clients.
      </p>

      <div className="tabs">
        <button className={`tab-btn ${tab === "requests" ? "active" : ""}`} onClick={() => setTab("requests")}>
          Demandes reçues ({requests.length})
        </button>
        <button className={`tab-btn ${tab === "services" ? "active" : ""}`} onClick={() => setTab("services")}>
          Mes prestations ({services.length})
        </button>
        <button className={`tab-btn ${tab === "publish" ? "active" : ""}`} onClick={() => setTab("publish")}>
          + Publier un service
        </button>
        <button className={`tab-btn ${tab === "profile" ? "active" : ""}`} onClick={() => setTab("profile")}>
          Mon Profil Pro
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

      {tab === "requests" && (
        <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          {requests.map((r) => (
            <div key={r.id} className="card">
              <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem" }}>
                <div>
                  <h3 style={{ fontWeight: 700 }}>{r.service_title}</h3>
                  <div style={{ fontSize: "0.86rem", color: "var(--text-muted)" }}>
                    De : {r.requester_name} ({r.requester_email}) • Budget : {formatXAF(r.budget_xaf)}
                  </div>
                </div>
                <select
                  className="select"
                  style={{ width: "auto" }}
                  value={r.status}
                  onChange={(e) => handleRequestStatus(r.id, e.target.value)}
                >
                  <option value="nouvelle">Nouvelle</option>
                  <option value="acceptee">Acceptée</option>
                  <option value="en_cours">En cours</option>
                  <option value="terminee">Terminée</option>
                  <option value="annulee">Annulée</option>
                </select>
                {r.requester && (
                  <Link
                    href={`/messages?participant=${r.requester}&name=${encodeURIComponent(
                      r.requester_name
                    )}`}
                    className="btn btn-secondary btn-sm"
                  >
                    <MessageSquare size={14} /> Discuter
                  </Link>
                )}
              </div>
              <p style={{ marginTop: "0.65rem", fontSize: "0.9rem" }}>{r.message}</p>
            </div>
          ))}
        </div>
      )}

      {tab === "services" && (
        <div className="grid grid-2">
          {services.map((s) => (
            <div key={s.id} className="card">
              <span className="badge badge-blue">{s.domain}</span>
              <h3 style={{ marginTop: "0.55rem", fontWeight: 700 }}>{s.title}</h3>
              <p style={{ fontSize: "0.88rem", color: "var(--text-muted)", marginTop: "0.3rem" }}>{s.description}</p>
              <div style={{ marginTop: "0.6rem", fontWeight: 700 }}>{formatXAF(s.price_xaf)}</div>
            </div>
          ))}
        </div>
      )}

      {tab === "publish" && (
        <form onSubmit={handlePublishService} className="card" style={{ maxWidth: "700px", display: "flex", flexDirection: "column", gap: "0.9rem" }}>
          <div>
            <label className="label">Titre du service</label>
            <input className="input" required value={newService.title} onChange={(e) => setNewService({ ...newService, title: e.target.value })} />
          </div>
          <div className="grid grid-2">
            <div>
              <label className="label">Domaine</label>
              <input className="input" required value={newService.domain} onChange={(e) => setNewService({ ...newService, domain: e.target.value })} />
            </div>
            <div>
              <label className="label">Tarif (FCFA)</label>
              <input type="number" className="input" value={newService.price_xaf} onChange={(e) => setNewService({ ...newService, price_xaf: e.target.value })} />
            </div>
          </div>
          <div>
            <label className="label">Compétences (virgules)</label>
            <input className="input" value={newService.skills} onChange={(e) => setNewService({ ...newService, skills: e.target.value })} />
          </div>
          <div>
            <label className="label">Description</label>
            <textarea className="textarea" rows={4} required value={newService.description} onChange={(e) => setNewService({ ...newService, description: e.target.value })} />
          </div>
          <button type="submit" className="btn btn-primary" style={{ alignSelf: "flex-start" }}>
            Publier le service
          </button>
        </form>
      )}

      {tab === "profile" && profile && (
        <div className="card" style={{ maxWidth: "680px" }}>
          <h3 style={{ fontWeight: 700 }}>{profile.business_name}</h3>
          <p style={{ color: "var(--text-muted)", marginTop: "0.35rem" }}>{profile.headline || profile.bio}</p>
          <p style={{ marginTop: "0.6rem", fontSize: "0.9rem" }}>
            Ville : {profile.city} • WhatsApp : {profile.whatsapp_number || "Non renseigné"}
          </p>
          {profile.whatsapp_number && (
            <a
              href={`https://wa.me/${profile.whatsapp_number.replace(/[^\d]/g, "")}`}
              target="_blank"
              rel="noopener noreferrer"
              className="btn btn-secondary btn-sm"
              style={{ marginTop: "0.75rem" }}
            >
              <MessageSquare size={14} /> Tester mon lien WhatsApp
            </a>
          )}
        </div>
      )}

      {tab === "notifs" && (
        <NotificationList
          onUnreadChange={setUnreadNotifications}
          emptyLabel="Aucune notification : les nouvelles demandes de service apparaîtront ici."
        />
      )}

      {tab === "messages" && <MessagingWorkspace />}
    </div>
  );
}
