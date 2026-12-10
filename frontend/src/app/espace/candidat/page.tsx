"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { Bell, Briefcase, Cpu, Sparkles, UserCheck } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { apiFetch } from "@/lib/api";
import {
  ApplicationItem,
  CandidateProfile,
  NotificationItem,
  Opportunity,
  PaginatedResponse,
  PrimeMatchBreakdown,
} from "@/types";

export default function CandidateWorkspacePage() {
  const { user, loading: authLoading } = useAuth();
  const [tab, setTab] = useState<"match" | "apps" | "profile" | "ai" | "notifs">("match");

  const [recommendations, setRecommendations] = useState<
    Array<{ opportunity: Opportunity; primematch: PrimeMatchBreakdown }>
  >([]);
  const [applications, setApplications] = useState<ApplicationItem[]>([]);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [profile, setProfile] = useState<CandidateProfile | null>(null);
  const [skillsInput, setSkillsInput] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  // Suite IA
  const [cvText, setCvText] = useState("");
  const [cvResult, setCvResult] = useState<Record<string, unknown> | null>(null);
  const [careerGoal, setCareerGoal] = useState("Full-Stack");
  const [careerResult, setCareerResult] = useState<Record<string, unknown> | null>(null);
  const [interviewRole, setInterviewRole] = useState("Développeur Full-Stack Python / Next.js");
  const [questions, setQuestions] = useState<
    Array<{ id: number; category: string; question: string; expected_points: string[] }>
  >([]);
  const [answerText, setAnswerText] = useState("");
  const [evalResult, setEvalResult] = useState<Record<string, unknown> | null>(null);

  useEffect(() => {
    if (!user || user.role !== "CANDIDAT") return;

    apiFetch<Array<{ opportunity: Opportunity; primematch: PrimeMatchBreakdown }>>(
      "/ai/primematch/recommendations/"
    )
      .then(setRecommendations)
      .catch(() => {});

    apiFetch<PaginatedResponse<ApplicationItem>>("/applications/")
      .then((res) => setApplications(res.results))
      .catch(() => {});

    apiFetch<PaginatedResponse<NotificationItem>>("/notifications/")
      .then((res) => setNotifications(res.results))
      .catch(() => {});

    apiFetch<CandidateProfile>("/auth/profile/candidate/")
      .then((p) => {
        setProfile(p);
        setSkillsInput(p.skills.map((s) => s.name).join(", "));
      })
      .catch(() => {});
  }, [user]);

  const handleSaveProfile = async (e: FormEvent) => {
    e.preventDefault();
    if (!profile) return;
    setStatusMsg(null);
    try {
      const updated = await apiFetch<CandidateProfile>("/auth/profile/candidate/", {
        method: "PATCH",
        body: JSON.stringify({
          headline: profile.headline,
          bio: profile.bio,
          years_of_experience: Number(profile.years_of_experience),
          education_level: profile.education_level,
          availability: profile.availability,
          skill_names: skillsInput
            .split(",")
            .map((s) => s.trim())
            .filter(Boolean),
        }),
      });
      setProfile(updated);
      setStatusMsg("Profil candidat mis à jour !");
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Erreur.");
    }
  };

  const runPrimeCV = async () => {
    const res = await apiFetch<Record<string, unknown>>("/ai/primecv/", {
      method: "POST",
      body: JSON.stringify({ raw_text: cvText }),
    });
    setCvResult(res);
  };

  const runPrimeCareer = async () => {
    const res = await apiFetch<Record<string, unknown>>("/ai/primecareer/", {
      method: "POST",
      body: JSON.stringify({ goal: careerGoal }),
    });
    setCareerResult(res);
  };

  const runGenerateQuestions = async () => {
    const res = await apiFetch<{
      questions: Array<{ id: number; category: string; question: string; expected_points: string[] }>;
    }>("/ai/primeinterview/questions/", {
      method: "POST",
      body: JSON.stringify({ role_title: interviewRole }),
    });
    setQuestions(res.questions);
    setEvalResult(null);
  };

  const runEvaluateAnswer = async () => {
    if (!questions.length || !answerText.trim()) return;
    const res = await apiFetch<Record<string, unknown>>("/ai/primeinterview/evaluate/", {
      method: "POST",
      body: JSON.stringify({
        question: questions[0].question,
        answer: answerText,
        expected_points: questions[0].expected_points,
      }),
    });
    setEvalResult(res);
  };

  const markAllRead = async () => {
    await apiFetch("/notifications/mark_all_read/", { method: "POST" });
    setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
  };

  if (authLoading) return <div className="container" style={{ paddingTop: "2rem" }}>Chargement...</div>;
  if (!user || user.role !== "CANDIDAT") {
    return (
      <div className="container" style={{ paddingTop: "2rem" }}>
        <div className="card">
          Espace réservé aux candidats. <Link href="/connexion" style={{ color: "var(--primary)" }}>Se connecter</Link>
        </div>
      </div>
    );
  }

  return (
    <div className="container" style={{ paddingTop: "2rem" }}>
      <div style={{ marginBottom: "1.25rem" }}>
        <h1 style={{ fontSize: "1.7rem", fontWeight: 800 }}>Espace Candidat — {user.full_name}</h1>
        <p style={{ color: "var(--text-muted)" }}>{profile?.headline || "Complétez votre profil pour optimiser vos scores PrimeMatch."}</p>
      </div>

      <div className="tabs">
        <button className={`tab-btn ${tab === "match" ? "active" : ""}`} onClick={() => setTab("match")}>
          <Sparkles size={14} /> Offres recommandées ({recommendations.length})
        </button>
        <button className={`tab-btn ${tab === "apps" ? "active" : ""}`} onClick={() => setTab("apps")}>
          <Briefcase size={14} /> Mes candidatures ({applications.length})
        </button>
        <button className={`tab-btn ${tab === "profile" ? "active" : ""}`} onClick={() => setTab("profile")}>
          <UserCheck size={14} /> Mon Profil & CV
        </button>
        <button className={`tab-btn ${tab === "ai" ? "active" : ""}`} onClick={() => setTab("ai")}>
          <Cpu size={14} /> Outils IA (PrimeCV / Career / Interview)
        </button>
        <button className={`tab-btn ${tab === "notifs" ? "active" : ""}`} onClick={() => setTab("notifs")}>
          <Bell size={14} /> Notifications ({notifications.filter((n) => !n.is_read).length})
        </button>
      </div>

      {statusMsg && (
        <div className="card" style={{ marginBottom: "1rem", background: "var(--accent-soft)" }}>
          {statusMsg}
        </div>
      )}

      {tab === "match" && (
        <div className="grid grid-2">
          {recommendations.map(({ opportunity, primematch }) => (
            <div key={opportunity.id} className="card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span className="badge badge-blue">{opportunity.opportunity_type}</span>
                <span className="badge badge-amber">PrimeMatch {primematch.total_score}%</span>
              </div>
              <h3 style={{ marginTop: "0.65rem", fontSize: "1.08rem" }}>
                <Link href={`/opportunites/${opportunity.slug}`}>{opportunity.title}</Link>
              </h3>
              <p style={{ fontSize: "0.86rem", color: "var(--text-muted)", marginTop: "0.25rem" }}>
                {opportunity.company.name} • {opportunity.location_city}
              </p>
              <div style={{ marginTop: "0.75rem", fontSize: "0.84rem" }}>
                <strong>Compétences correspondantes :</strong>{" "}
                {primematch.matched_skills.join(", ") || "Aucune détectée"}
              </div>
              {primematch.missing_skills.length > 0 && (
                <div style={{ fontSize: "0.84rem", color: "var(--text-muted)", marginTop: "0.25rem" }}>
                  <strong>À compléter :</strong> {primematch.missing_skills.join(", ")}
                </div>
              )}
              <div style={{ marginTop: "0.9rem" }}>
                <Link href={`/opportunites/${opportunity.slug}`} className="btn btn-primary btn-sm">
                  Consulter et postuler
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === "apps" && (
        <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          {applications.length === 0 ? (
            <div className="card">Aucune candidature déposée pour le moment.</div>
          ) : (
            applications.map((app) => (
              <div key={app.id} className="card">
                <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem" }}>
                  <div>
                    <h3 style={{ fontWeight: 700 }}>{app.opportunity_detail.title}</h3>
                    <div style={{ fontSize: "0.88rem", color: "var(--text-muted)" }}>
                      {app.opportunity_detail.company.name} • PrimeMatch {app.match_score}%
                    </div>
                  </div>
                  <span className="badge badge-blue">{app.status}</span>
                </div>
                {app.status_history.length > 0 && (
                  <div style={{ marginTop: "0.75rem", paddingTop: "0.75rem", borderTop: "1px solid var(--border)", fontSize: "0.84rem" }}>
                    <strong>Historique :</strong>
                    {app.status_history.map((h) => (
                      <div key={h.id} style={{ color: "var(--text-muted)", marginTop: "0.2rem" }}>
                        • {h.new_status} — {h.comment || "Mis à jour"} ({new Date(h.created_at).toLocaleDateString("fr-FR")})
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      )}

      {tab === "profile" && profile && (
        <form onSubmit={handleSaveProfile} className="card" style={{ display: "flex", flexDirection: "column", gap: "1rem", maxWidth: "740px" }}>
          <div>
            <label className="label">Titre professionnel</label>
            <input
              className="input"
              value={profile.headline}
              onChange={(e) => setProfile({ ...profile, headline: e.target.value })}
            />
          </div>
          <div>
            <label className="label">Compétences (séparées par des virgules)</label>
            <input
              className="input"
              value={skillsInput}
              onChange={(e) => setSkillsInput(e.target.value)}
              placeholder="Python, Django, React, PostgreSQL"
            />
          </div>
          <div className="grid grid-2">
            <div>
              <label className="label">Années d&apos;expérience</label>
              <input
                type="number"
                className="input"
                min={0}
                value={profile.years_of_experience}
                onChange={(e) => setProfile({ ...profile, years_of_experience: Number(e.target.value) })}
              />
            </div>
            <div>
              <label className="label">Niveau d&apos;études</label>
              <select
                className="select"
                value={profile.education_level}
                onChange={(e) => setProfile({ ...profile, education_level: e.target.value })}
              >
                <option value="bac">Baccalauréat</option>
                <option value="bac_2">Bac+2 (BTS / DUT)</option>
                <option value="licence">Licence / Bachelor</option>
                <option value="master">Master / Ingénieur</option>
                <option value="doctorat">Doctorat</option>
              </select>
            </div>
          </div>
          <div>
            <label className="label">Présentation / Bio</label>
            <textarea
              className="textarea"
              rows={4}
              value={profile.bio}
              onChange={(e) => setProfile({ ...profile, bio: e.target.value })}
            />
          </div>
          <button type="submit" className="btn btn-primary" style={{ alignSelf: "flex-start" }}>
            Enregistrer mon profil
          </button>
        </form>
      )}

      {tab === "ai" && (
        <div className="grid grid-3" style={{ alignItems: "start" }}>
          {/* PrimeCV */}
          <div className="card" style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
            <h3 style={{ fontWeight: 700 }}>PrimeCV — Assistance au CV</h3>
            <textarea
              className="textarea"
              rows={4}
              placeholder="Collez un extrait de votre CV ou vos expériences (ex: J'ai fait une API Python...)"
              value={cvText}
              onChange={(e) => setCvText(e.target.value)}
            />
            <button type="button" onClick={runPrimeCV} className="btn btn-primary btn-sm">
              Analyser & Améliorer
            </button>
            {cvResult && (
              <div style={{ fontSize: "0.84rem", background: "var(--surface-muted)", padding: "0.75rem", borderRadius: "10px" }}>
                <div><strong>Score complétude :</strong> {String(cvResult.completeness_score)}%</div>
                <div style={{ marginTop: "0.35rem" }}><strong>Accroche :</strong> {String(cvResult.improved_headline)}</div>
                <div style={{ marginTop: "0.35rem" }}>
                  <strong>Conseils :</strong> {(cvResult.recommendations as string[] | undefined)?.join(" • ")}
                </div>
              </div>
            )}
          </div>

          {/* PrimeCareer */}
          <div className="card" style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
            <h3 style={{ fontWeight: 700 }}>PrimeCareer — Orientation</h3>
            <input
              className="input"
              placeholder="Objectif métier (ex: Full-Stack, Data)"
              value={careerGoal}
              onChange={(e) => setCareerGoal(e.target.value)}
            />
            <button type="button" onClick={runPrimeCareer} className="btn btn-primary btn-sm">
              Analyser mon parcours
            </button>
            {careerResult && (
              <div style={{ fontSize: "0.84rem", background: "var(--surface-muted)", padding: "0.75rem", borderRadius: "10px" }}>
                <div>
                  <strong>Compétences demandées à acquérir :</strong>{" "}
                  {(careerResult.priority_skills_to_learn as string[] | undefined)?.join(", ") || "Aucune lacune majeure"}
                </div>
                {(careerResult.recommended_tracks as Array<{ title: string; affinity_percent: number }> | undefined)
                  ?.slice(0, 2)
                  .map((t) => (
                    <div key={t.title} style={{ marginTop: "0.4rem" }}>
                      • {t.title} ({t.affinity_percent}% affinité)
                    </div>
                  ))}
              </div>
            )}
          </div>

          {/* PrimeInterview */}
          <div className="card" style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
            <h3 style={{ fontWeight: 700 }}>PrimeInterview — Simulation</h3>
            <input
              className="input"
              value={interviewRole}
              onChange={(e) => setInterviewRole(e.target.value)}
            />
            <button type="button" onClick={runGenerateQuestions} className="btn btn-primary btn-sm">
              Générer des questions
            </button>
            {questions.length > 0 && (
              <>
                <div style={{ fontSize: "0.85rem", fontWeight: 600 }}>{questions[0].question}</div>
                <textarea
                  className="textarea"
                  rows={3}
                  placeholder="Rédigez votre réponse (méthode STAR)..."
                  value={answerText}
                  onChange={(e) => setAnswerText(e.target.value)}
                />
                <button type="button" onClick={runEvaluateAnswer} className="btn btn-accent btn-sm">
                  Évaluer ma réponse
                </button>
              </>
            )}
            {evalResult && (
              <div style={{ fontSize: "0.84rem", background: "var(--accent-soft)", padding: "0.75rem", borderRadius: "10px" }}>
                <div><strong>Note globale :</strong> {String(evalResult.overall_score)}/100</div>
                <div style={{ marginTop: "0.3rem" }}>
                  {(evalResult.feedback as string[] | undefined)?.join(" ")}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {tab === "notifs" && (
        <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
          <div style={{ display: "flex", justifyContent: "flex-end" }}>
            <button type="button" onClick={markAllRead} className="btn btn-secondary btn-sm">
              Tout marquer comme lu
            </button>
          </div>
          {notifications.map((n) => (
            <div
              key={n.id}
              className="card"
              style={{ borderLeft: n.is_read ? "1px solid var(--border)" : "4px solid var(--primary)" }}
            >
              <div style={{ fontWeight: 700 }}>{n.title}</div>
              <p style={{ fontSize: "0.9rem", color: "var(--text-muted)" }}>{n.message}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
