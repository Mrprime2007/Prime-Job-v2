"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { MessageSquare, Navigation } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { detectUserLocation } from "@/lib/geo";
import { PaginatedResponse, ServiceOffering } from "@/types";
import { ServiceCard } from "@/components/ServiceCard";
import { useAuth } from "@/context/AuthContext";

export default function ServicesPage() {
  const { user } = useAuth();
  const [services, setServices] = useState<ServiceOffering[]>([]);
  const [query, setQuery] = useState("");
  const [city, setCity] = useState("");
  const [selectedService, setSelectedService] = useState<ServiceOffering | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [form, setForm] = useState({
    requester_name: "",
    requester_email: "",
    requester_phone: "",
    budget_xaf: "",
    message: "",
  });
  const [feedback, setFeedback] = useState<string | null>(null);

  useEffect(() => {
    if (user) {
      setForm((prev) => ({
        ...prev,
        requester_name: user.full_name || prev.requester_name,
        requester_email: user.email || prev.requester_email,
        requester_phone: user.phone || prev.requester_phone,
      }));
    }
  }, [user]);

  const loadServices = useCallback(async (q: string, c: string) => {
    const params = new URLSearchParams();
    if (q) params.set("q", q);
    if (c) params.set("city", c);
    setLoading(true);
    setLoadError(null);
    try {
      const res = await apiFetch<PaginatedResponse<ServiceOffering>>(`/services/?${params.toString()}`);
      setServices(res.results);
    } catch (err) {
      setServices([]);
      setLoadError(err instanceof Error ? err.message : "Impossible de charger les services.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadServices(query, city);
  }, [query, city, loadServices]);

  const handleRequestSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!selectedService) return;
    try {
      await apiFetch("/services/requests/", {
        method: "POST",
        body: JSON.stringify({
          service: selectedService.id,
          requester_name: form.requester_name,
          requester_email: form.requester_email,
          requester_phone: form.requester_phone,
          budget_xaf: form.budget_xaf ? Number(form.budget_xaf) : null,
          message: form.message,
        }),
      });
      setFeedback(`Demande envoyée avec succès à ${selectedService.provider.business_name} !`);
      setSelectedService(null);
      setForm((prev) => ({ ...prev, message: "", budget_xaf: "" }));
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : "Erreur lors de l'envoi.");
    }
  };

  return (
    <div className="container" style={{ paddingTop: "2rem" }}>
      <h1 style={{ fontSize: "1.8rem", fontWeight: 800 }}>Services professionnels</h1>
      <p style={{ color: "var(--text-muted)", marginBottom: "1.25rem" }}>
        Découvrez des prestataires vérifiés et soumettez vos demandes de prestations directement.
      </p>

      {feedback && (
        <div className="card" style={{ marginBottom: "1.25rem", background: "var(--accent-soft)" }}>
          {feedback}
        </div>
      )}

      <div className="card" style={{ marginBottom: "1.5rem" }}>
        <div className="grid grid-3" style={{ alignItems: "center" }}>
          <input
            className="input"
            placeholder="Rechercher un service ou une compétence (ex: Figma, Next.js, CV)..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <input
            className="input"
            placeholder="Ville (ex: Yaoundé, Douala)"
            value={city}
            onChange={(e) => setCity(e.target.value)}
          />
          <button
            type="button"
            className="btn btn-accent"
            onClick={async () => {
              try {
                const geo = await detectUserLocation();
                setCity(geo.city);
                setFeedback(`Services filtrés autour de ${geo.city}`);
              } catch (err) {
                setFeedback(err instanceof Error ? err.message : "Géolocalisation refusée.");
              }
            }}
          >
            <Navigation size={15} /> Autour de moi (GPS)
          </button>
        </div>
      </div>

      {loading ? (
        <div className="card">Chargement des services...</div>
      ) : loadError ? (
        <div className="card" style={{ textAlign: "center" }}>
          <p style={{ color: "var(--danger)", marginBottom: "0.75rem" }}>{loadError}</p>
          <button type="button" className="btn btn-secondary btn-sm" onClick={() => void loadServices(query, city)}>
            R?essayer
          </button>
        </div>
      ) : services.length === 0 ? (
        <div className="card" style={{ textAlign: "center", color: "var(--text-muted)" }}>
          Aucun service ne correspond ? ces crit?res pour le moment.
        </div>
      ) : (
        <div className="grid grid-3">
          {services.map((srv) => (
            <ServiceCard key={srv.id} service={srv} onContact={setSelectedService} />
          ))}
        </div>
      )}

      {selectedService && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(15, 23, 42, 0.55)",
            display: "grid",
            placeItems: "center",
            padding: "1rem",
            zIndex: 60,
          }}
        >
          <div className="card" style={{ width: "100%", maxWidth: "520px" }}>
            <h2 style={{ fontSize: "1.2rem", fontWeight: 700, marginBottom: "0.75rem" }}>
              Contacter pour : {selectedService.title}
            </h2>
            <form onSubmit={handleRequestSubmit} style={{ display: "flex", flexDirection: "column", gap: "0.85rem" }}>
              <input
                className="input"
                required
                placeholder="Votre nom complet"
                value={form.requester_name}
                onChange={(e) => setForm({ ...form, requester_name: e.target.value })}
              />
              <input
                className="input"
                type="email"
                required
                placeholder="Votre email"
                value={form.requester_email}
                onChange={(e) => setForm({ ...form, requester_email: e.target.value })}
              />
              <div className="grid grid-2">
                <input
                  className="input"
                  placeholder="Téléphone / WhatsApp"
                  value={form.requester_phone}
                  onChange={(e) => setForm({ ...form, requester_phone: e.target.value })}
                />
                <input
                  className="input"
                  type="number"
                  placeholder="Budget estimé (FCFA)"
                  value={form.budget_xaf}
                  onChange={(e) => setForm({ ...form, budget_xaf: e.target.value })}
                />
              </div>
              <textarea
                className="textarea"
                rows={4}
                required
                placeholder="Décrivez votre besoin, vos délais et vos attentes..."
                value={form.message}
                onChange={(e) => setForm({ ...form, message: e.target.value })}
              />
              {user?.role === "CANDIDAT" && (
                <Link
                  href={`/messages?participant=${
                    selectedService.provider.user.id
                  }&name=${encodeURIComponent(
                    selectedService.provider.business_name ||
                      selectedService.provider.user.full_name
                  )}`}
                  className="btn btn-secondary btn-sm"
                  style={{ alignSelf: "flex-start" }}
                >
                  <MessageSquare size={14} /> Discuter en direct
                </Link>
              )}
              <div style={{ display: "flex", justifyContent: "flex-end", gap: "0.6rem" }}>
                <button type="button" className="btn btn-secondary" onClick={() => setSelectedService(null)}>
                  Annuler
                </button>
                <button type="submit" className="btn btn-primary">
                  Envoyer la demande
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
