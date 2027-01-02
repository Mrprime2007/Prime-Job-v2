"use client";

import { useParams } from "next/navigation";
import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { Building2, CheckCircle2, Flag, MapPin, MessageSquare, Send, Sparkles } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { apiFetch, formatXAF } from "@/lib/api";
import { Opportunity, PrimeMatchBreakdown } from "@/types";

export default function OpportunityDetailPage() {
  const { slug } = useParams<{ slug: string }>();
  const { user } = useAuth();
  const [opportunity, setOpportunity] = useState<Opportunity | null>(null);
  const [match, setMatch] = useState<PrimeMatchBreakdown | null>(null);
  const [matchLoading, setMatchLoading] = useState(false);
  const [coverLetter, setCoverLetter] = useState("");
  const [cvFile, setCvFile] = useState<File | null>(null);
  const [extraDocument, setExtraDocument] = useState<File | null>(null);
  const [feedback, setFeedback] = useState<{ type: "ok" | "err"; text: string } | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  useEffect(() => {
    if (!slug) return;
    let active = true;
    setLoading(true);
    setLoadError(null);
    apiFetch<Opportunity>(`/opportunities/${slug}/`)
      .then((data) => {
        if (active) setOpportunity(data);
      })
      .catch((err) => {
        if (!active) return;
        setOpportunity(null);
        setLoadError(err instanceof Error ? err.message : "Impossible de charger cette opportunité.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [slug]);

  useEffect(() => {
    if (!slug || user?.role !== "CANDIDAT") return;
    let active = true;
    setMatchLoading(true);
    apiFetch<PrimeMatchBreakdown>(`/ai/primematch/${slug}/`)
      .then((res) => {
        if (active) setMatch(res);
      })
      .catch(() => {})
      .finally(() => {
        if (active) setMatchLoading(false);
      });
    return () => {
      active = false;
    };
  }, [slug, user]);

  const handleApply = async (e: FormEvent) => {
    e.preventDefault();
    if (!opportunity) return;
    setSubmitting(true);
    setFeedback(null);
    try {
      const formData = new FormData();
      formData.append("opportunity_id", String(opportunity.id));
      formData.append("cover_letter", coverLetter);
      if (cvFile) formData.append("cv_file", cvFile);
      if (extraDocument) formData.append("extra_document", extraDocument);

      await apiFetch("/applications/", {
        method: "POST",
        body: formData,
      });
      setFeedback({ type: "ok", text: "Votre candidature a été transmise avec succès !" });
      setCoverLetter("");
      setCvFile(null);
      setExtraDocument(null);
    } catch (err) {
      setFeedback({
        type: "err",
        text: err instanceof Error ? err.message : "Erreur lors de la candidature.",
      });
    } finally {
      setSubmitting(false);
    }
  };

  const handleReport = async () => {
    if (!opportunity || !user) return;
    const reason = window.prompt("Motif du signalement (ex: offre frauduleuse, contenu inapproprié) :");
    if (!reason) return;
    try {
      await apiFetch("/moderation/reports/", {
        method: "POST",
        body: JSON.stringify({
          target_type: "opportunity",
          target_id: opportunity.id,
          reason,
        }),
      });
      setFeedback({ type: "ok", text: "Signalement enregistré pour examen par l'administration." });
    } catch (err) {
      setFeedback({ type: "err", text: err instanceof Error ? err.message : "Erreur." });
    }
  };

  if (loading) {
    return (
      <div className="container" style={{ paddingTop: "2rem" }}>
        <div className="card">Chargement de l&apos;opportunité...</div>
      </div>
    );
  }

  if (loadError || !opportunity) {
    return (
      <div className="container" style={{ paddingTop: "2rem", maxWidth: "760px" }}>
        <div className="card" style={{ textAlign: "center" }}>
          <h1 style={{ fontSize: "1.2rem", fontWeight: 800, marginBottom: "0.5rem" }}>
            Opportunité introuvable
          </h1>
          <p style={{ color: "var(--text-muted)", marginBottom: "1rem" }}>
            {loadError || "Cette offre n'est pas disponible ou a été retirée."}
          </p>
          <Link href="/opportunites" className="btn btn-primary">
            Voir les opportunités
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="container" style={{ paddingTop: "2rem" }}>
      <div className="grid grid-3" style={{ alignItems: "start" }}>
        <div style={{ gridColumn: "span 2", display: "flex", flexDirection: "column", gap: "1.25rem" }}>
          <div className="card card-accent-top">
            <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.75rem" }}>
              <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
                <span className="badge badge-blue">{opportunity.opportunity_type}</span>
                <span className="badge badge-gray">{opportunity.domain}</span>
                <span className="badge badge-gray">{opportunity.work_mode}</span>
              </div>
              {user && (
                <button type="button" onClick={handleReport} className="btn btn-secondary btn-sm">
                  <Flag size={14} /> Signaler
                </button>
              )}
            </div>

            <h1 className="page-title" style={{ marginTop: "0.75rem" }}>
              {opportunity.title}
            </h1>

            <div style={{ display: "flex", flexWrap: "wrap", gap: "1rem", marginTop: "0.5rem", color: "var(--text-muted)", fontSize: "0.92rem" }}>
              <span style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
                <Building2 size={15} /> {opportunity.company?.name}
                {opportunity.company?.is_verified && <CheckCircle2 size={15} color="var(--accent)" />}
              </span>
              <span style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
                <MapPin size={15} /> {opportunity.location_city}, {opportunity.location_country}
              </span>
            </div>

            <div style={{ marginTop: "1.5rem" }}>
              <h2 style={{ fontSize: "1.08rem", fontWeight: 700, marginBottom: "0.45rem" }}>Description</h2>
              <p style={{ whiteSpace: "pre-line", color: "var(--text-muted)" }}>{opportunity.description}</p>
            </div>

            {opportunity.missions && (
              <div style={{ marginTop: "1.25rem" }}>
                <h2 style={{ fontSize: "1.08rem", fontWeight: 700, marginBottom: "0.45rem" }}>Missions principales</h2>
                <p style={{ whiteSpace: "pre-line", color: "var(--text-muted)" }}>{opportunity.missions}</p>
              </div>
            )}

            <div style={{ marginTop: "1.25rem" }}>
              <h2 style={{ fontSize: "1.08rem", fontWeight: 700, marginBottom: "0.5rem" }}>Compétences recherchées</h2>
              <div style={{ display: "flex", flexWrap: "wrap", gap: "0.45rem" }}>
                {opportunity.required_skills.map((s) => (
                  <span key={s.id} className="badge badge-blue">
                    {s.name}
                  </span>
                ))}
              </div>
            </div>
          </div>

          {/* Candidature Form */}
          <div className="card">
            <h2 style={{ fontSize: "1.2rem", fontWeight: 700, marginBottom: "0.75rem" }}>
              Postuler à cette opportunité
            </h2>
            {feedback && (
              <div
                className="card"
                style={{
                  marginBottom: "1rem",
                  background: feedback.type === "ok" ? "var(--accent-soft)" : "var(--danger-soft)",
                  borderColor: "transparent",
                }}
              >
                {feedback.text}
              </div>
            )}
            {user?.role === "CANDIDAT" ? (
              <form onSubmit={handleApply} style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
                <div>
                  <label className="label">Message de motivation</label>
                  <textarea
                    className="textarea"
                    rows={4}
                    required
                    value={coverLetter}
                    onChange={(e) => setCoverLetter(e.target.value)}
                    placeholder="Expliquez brièvement pourquoi votre profil correspond à ce poste..."
                  />
                </div>
                <div>
                  <label className="label">CV (PDF/DOCX, optionnel si déjà dans votre profil)</label>
                  <input
                    type="file"
                    accept=".pdf,.doc,.docx"
                    onChange={(e) => setCvFile(e.target.files?.[0] || null)}
                  />
                </div>
                <div>
                  <label className="label">Pièce jointe complémentaire (optionnel)</label>
                  <input
                    type="file"
                    accept=".pdf,.doc,.docx"
                    onChange={(e) => setExtraDocument(e.target.files?.[0] || null)}
                  />
                  <p style={{ fontSize: "0.78rem", color: "var(--text-muted)", marginTop: "0.3rem" }}>
                    Diplôme, attestation, portfolio ou lettre déjà rédigée (PDF ou DOCX).
                  </p>
                </div>
                <button type="submit" className="btn btn-primary" disabled={submitting}>
                  <Send size={16} />
                  <span>{submitting ? "Envoi..." : "Soumettre ma candidature"}</span>
                </button>
              </form>
            ) : (
              <p style={{ color: "var(--text-muted)" }}>
                Connectez-vous avec un compte <strong>Candidat</strong> pour déposer votre candidature.
              </p>
            )}
          </div>
        </div>

        {/* Sidebar */}
        <aside style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
          <div className="card">
            <h3 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.85rem" }}>
              Informations clés
            </h3>
            <div style={{ display: "flex", flexDirection: "column", gap: "0.6rem", fontSize: "0.92rem" }}>
              <div><strong>Niveau :</strong> {opportunity.experience_level}</div>
              <div><strong>Études :</strong> {opportunity.education_level || "Non précisé"}</div>
              {opportunity.opportunity_type === "EMPLOI" ? (
                <>
                  <div><strong>Contrat :</strong> {opportunity.contract_type}</div>
                  <div>
                    <strong>Rémunération :</strong>{" "}
                    {opportunity.salary_min ? formatXAF(opportunity.salary_min) : "Selon profil"}
                    {opportunity.salary_max ? ` — ${formatXAF(opportunity.salary_max)}` : ""}
                  </div>
                </>
              ) : (
                <>
                  <div><strong>Type de stage :</strong> {opportunity.internship_type}</div>
                  <div><strong>Durée :</strong> {opportunity.duration_months || "Non précisée"} mois</div>
                  <div><strong>Gratification :</strong> {formatXAF(opportunity.stipend_xaf)}</div>
                </>
              )}
              <div><strong>Date limite :</strong> {opportunity.deadline || "Ouverte"}</div>
            </div>
          </div>

          <div className="card">
            <h3 style={{ fontSize: "1.05rem", fontWeight: 700, marginBottom: "0.6rem" }}>
              Une question sur l&apos;offre ?
            </h3>
            <p style={{ fontSize: "0.88rem", color: "var(--text-muted)", marginBottom: "0.75rem" }}>
              Échangez directement et en privé avec l&apos;entreprise. Vous pourrez partager votre
              numéro WhatsApp en un clic.
            </p>
            {user?.role === "CANDIDAT" && opportunity.company?.owner?.id ? (
              <Link
                href={`/messages?participant=${opportunity.company.owner.id}&opportunity=${
                  opportunity.id
                }&name=${encodeURIComponent(opportunity.company.name || "Entreprise")}`}
                className="btn btn-primary btn-sm"
              >
                <MessageSquare size={14} /> Contacter l&apos;entreprise
              </Link>
            ) : (
              <Link href="/connexion" className="btn btn-secondary btn-sm">
                Se connecter pour discuter
              </Link>
            )}
          </div>

          {opportunity.latitude && opportunity.longitude && (
            <div className="card" style={{ padding: "0.9rem" }}>
              <h3 style={{ fontSize: "1rem", fontWeight: 700, marginBottom: "0.6rem" }}>
                Localisation ({opportunity.location_city})
              </h3>
              <iframe
                title={`Carte ${opportunity.location_city}`}
                style={{ width: "100%", height: "200px", border: "0", borderRadius: "10px" }}
                src={`https://www.openstreetmap.org/export/embed.html?bbox=${opportunity.longitude - 0.08},${opportunity.latitude - 0.08},${opportunity.longitude + 0.08},${opportunity.latitude + 0.08}&layer=mapnik&marker=${opportunity.latitude},${opportunity.longitude}`}
              />
            </div>
          )}

          {!match && matchLoading && (
            <div className="card" style={{ fontSize: "0.86rem", color: "var(--text-muted)" }}>
              <Sparkles size={15} style={{ verticalAlign: "middle", marginRight: 6 }} />
              Analyse PrimeMatch et conseil du coach Gemini en cours...
            </div>
          )}

          {match && (
            <div className="card" style={{ borderColor: "var(--primary)" }}>
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "0.5rem", flexWrap: "wrap" }}>
                <div style={{ display: "flex", alignItems: "center", gap: "0.45rem", fontWeight: 800, color: "var(--primary-dark)" }}>
                  <Sparkles size={18} /> PrimeMatch : {match.total_score}%
                </div>
                {match.ai_source === "gemini" && (
                  <span className="badge" style={{ background: "var(--primary-soft)", color: "var(--primary)" }}>
                    Coach Gemini actif
                  </span>
                )}
              </div>
              <p style={{ fontSize: "0.86rem", color: "var(--text-muted)", margin: "0.4rem 0 0.85rem" }}>
                {match.verdict}
              </p>
              {match.ai_coach && (
                <div
                  style={{
                    background: "var(--surface-muted)",
                    borderRadius: "12px",
                    padding: "0.75rem",
                    marginBottom: "0.85rem",
                    fontSize: "0.84rem",
                  }}
                >
                  <strong style={{ display: "flex", alignItems: "center", gap: "0.35rem" }}>
                    <Sparkles size={14} /> Conseil Gemini
                  </strong>
                  {match.ai_coach.message && (
                    <p style={{ margin: "0.4rem 0 0" }}>{match.ai_coach.message}</p>
                  )}
                  {match.ai_coach.priorities && match.ai_coach.priorities.length > 0 && (
                    <ul style={{ margin: "0.4rem 0 0", paddingLeft: "1.1rem", display: "grid", gap: "0.25rem" }}>
                      {match.ai_coach.priorities.map((item) => (
                        <li key={item}>{item}</li>
                      ))}
                    </ul>
                  )}
                </div>
              )}
              <div style={{ display: "flex", flexDirection: "column", gap: "0.55rem", fontSize: "0.84rem" }}>
                <div>
                  Compétences ({match.weights.skills}%) : {match.breakdown.skills_score}%
                  <div className="progress-track"><div className="progress-fill" style={{ width: `${match.breakdown.skills_score}%` }} /></div>
                </div>
                <div>
                  Expérience ({match.weights.experience}%) : {match.breakdown.experience_score}%
                  <div className="progress-track"><div className="progress-fill" style={{ width: `${match.breakdown.experience_score}%` }} /></div>
                </div>
                <div>
                  Localisation ({match.weights.location}%) : {match.breakdown.location_score}%
                  <div className="progress-track"><div className="progress-fill" style={{ width: `${match.breakdown.location_score}%` }} /></div>
                </div>
              </div>
              {match.missing_skills.length > 0 && (
                <div style={{ marginTop: "0.85rem", fontSize: "0.82rem" }}>
                  <strong>À renforcer :</strong> {match.missing_skills.join(", ")}
                </div>
              )}
              {match.must_have_skills && match.must_have_skills.length > 0 && (
                <div style={{ marginTop: "0.5rem", fontSize: "0.82rem" }}>
                  <strong>Essentielles :</strong> {match.must_have_skills.join(" · ")}
                </div>
              )}
              {match.related_skills && match.related_skills.length > 0 && (
                <div style={{ marginTop: "0.4rem", fontSize: "0.8rem", color: "var(--text-muted)" }}>
                  Transfert reconnu :{" "}
                  {match.related_skills
                    .slice(0, 3)
                    .map((item) => `${item.candidate} → ${item.required}`)
                    .join(" · ")}
                </div>
              )}
              <div style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem", marginTop: "0.7rem" }}>
                <span className="badge">Confiance {match.confidence}%</span>
                {typeof match.profile_completion === "number" && (
                  <span className="badge">Profil complété {match.profile_completion}%</span>
                )}
              </div>
              {match.quick_wins && match.quick_wins.length > 0 && (
                <details style={{ marginTop: "0.7rem", fontSize: "0.82rem" }}>
                  <summary style={{ cursor: "pointer", fontWeight: 700 }}>
                    Plan d&apos;action ({match.quick_wins.length})
                  </summary>
                  <ul style={{ margin: "0.45rem 0 0", paddingLeft: "1.05rem", display: "grid", gap: "0.3rem" }}>
                    {match.quick_wins.map((win) => (
                      <li key={win.action}>
                        <strong>{win.action}</strong>{" "}
                        <span style={{ color: "var(--text-muted)" }}>({win.impact})</span>
                        <br />
                        <span style={{ color: "var(--text-muted)" }}>{win.why}</span>
                      </li>
                    ))}
                  </ul>
                </details>
              )}
              {match.interview_focus && match.interview_focus.length > 0 && (
                <details style={{ marginTop: "0.5rem", fontSize: "0.82rem" }}>
                  <summary style={{ cursor: "pointer", fontWeight: 700 }}>Préparer l&apos;entretien</summary>
                  <ul style={{ margin: "0.45rem 0 0", paddingLeft: "1.05rem", display: "grid", gap: "0.3rem" }}>
                    {match.interview_focus.map((focus) => (
                      <li key={focus}>{focus}</li>
                    ))}
                  </ul>
                </details>
              )}
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}
