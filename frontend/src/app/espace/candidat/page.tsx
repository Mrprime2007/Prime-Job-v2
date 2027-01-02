"use client";

import Link from "next/link";
import { FormEvent, Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  Bell,
  Briefcase,
  Cpu,
  FileText,
  Mail,
  MessageSquare,
  Paperclip,
  Sparkles,
  Upload,
  UserCheck,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { apiFetch } from "@/lib/api";
import { PrimeCVWorkspace } from "@/components/ai/PrimeCVWorkspace";
import { PrimeCoverLetterWorkspace } from "@/components/ai/PrimeCoverLetterWorkspace";
import { MessagingWorkspace } from "@/components/messaging/MessagingWorkspace";
import { NotificationList } from "@/components/notifications/NotificationList";
import {
  ApplicationItem,
  CandidateProfile,
  CVStyleOption,
  CVTypeOption,
  JobFamilyListResponse,
  JobFamilyOption,
  Opportunity,
  PaginatedResponse,
  PrimeMatchBreakdown,
} from "@/types";

type AiTab = "cv" | "letter" | "career" | "interview";

type InterviewQuestion = {
  id: number;
  category: string;
  competency?: string;
  question: string;
  expected_points: string[];
  star_focus?: string;
  follow_up?: string;
  answer_tips?: string[] | string;
  target_seconds?: number;
  difficulty?: string;
  gemini_tip?: string;
  gemini_follow_up?: string;
  gemini_star_focus?: string;
  gemini_question?: string;
};

type InterviewAiReview = {
  personalized_feedback?: string;
  strengths?: string[];
  improvements?: string[];
  model_answer?: string;
  follow_up_question?: string;
};

function CandidateWorkspaceInner() {
  const { user, loading: authLoading } = useAuth();
  const searchParams = useSearchParams();
  const [tab, setTab] = useState<"match" | "apps" | "profile" | "ai" | "notifs" | "messages">("match");
  const [aiTab, setAiTab] = useState<AiTab>("cv");

  // Deep-linking (mobile app / shortcuts): /espace/candidat?tab=ai&ai=cv|career|interview|letter
  useEffect(() => {
    const requestedTab = searchParams.get("tab");
    const requestedAi = searchParams.get("ai");
    if (requestedTab === "match" || requestedTab === "apps" || requestedTab === "profile" || requestedTab === "ai" || requestedTab === "notifs" || requestedTab === "messages") {
      setTab(requestedTab);
    }
    if (requestedAi === "cv" || requestedAi === "letter" || requestedAi === "career" || requestedAi === "interview") {
      setAiTab(requestedAi);
      setTab("ai");
    }
  }, [searchParams]);

  const [recommendations, setRecommendations] = useState<
    Array<{ opportunity: Opportunity; primematch: PrimeMatchBreakdown }>
  >([]);
  const [applications, setApplications] = useState<ApplicationItem[]>([]);
  const [unreadNotifications, setUnreadNotifications] = useState(0);
  const [profile, setProfile] = useState<CandidateProfile | null>(null);
  const [skillsInput, setSkillsInput] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [uploadingCv, setUploadingCv] = useState(false);

  // Référentiels partagés par les ateliers PrimeCV / PrimeLettre.
  const [jobFamilies, setJobFamilies] = useState<JobFamilyOption[]>([]);
  const [cvTypes, setCvTypes] = useState<CVTypeOption[]>([]);
  const [cvStyles, setCvStyles] = useState<CVStyleOption[]>([]);
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);

  // PrimeCareer / PrimeInterview
  const [careerGoal, setCareerGoal] = useState("Full-Stack");
  const [careerResult, setCareerResult] = useState<Record<string, unknown> | null>(null);
  const [interviewRole, setInterviewRole] = useState("Développeur Full-Stack Python / Next.js");
  const [questions, setQuestions] = useState<InterviewQuestion[]>([]);
  const [interviewAiSource, setInterviewAiSource] = useState<string | null>(null);
  const [questionsLoading, setQuestionsLoading] = useState(false);
  const [evalLoading, setEvalLoading] = useState(false);
  const [activeQuestion, setActiveQuestion] = useState(0);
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

    apiFetch<{ unread_count: number }>("/notifications/unread_count/")
      .then((res) => setUnreadNotifications(res.unread_count))
      .catch(() => {});

    apiFetch<CandidateProfile>("/auth/profile/candidate/")
      .then((p) => {
        setProfile(p);
        setSkillsInput(p.skills.map((s) => s.name).join(", "));
      })
      .catch(() => {});

    apiFetch<JobFamilyListResponse>("/ai/job-families/")
      .then((res) => {
        setJobFamilies(res.families);
        setCvTypes(res.cv_types || []);
        setCvStyles(res.cv_styles || []);
      })
      .catch(() => {});

    apiFetch<PaginatedResponse<Opportunity>>("/opportunities/")
      .then((res) => setOpportunities(res.results))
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

  const handleCvUpload = async (file: File | null) => {
    if (!file) return;
    setUploadingCv(true);
    setStatusMsg(null);
    try {
      const formData = new FormData();
      formData.append("cv_file", file);
      const updated = await apiFetch<CandidateProfile>("/auth/profile/candidate/", {
        method: "PATCH",
        body: formData,
      });
      setProfile(updated);
      setStatusMsg("CV enregistré dans votre profil.");
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Erreur lors de l'envoi du CV.");
    } finally {
      setUploadingCv(false);
    }
  };

  const runPrimeCareer = async () => {
    const res = await apiFetch<Record<string, unknown>>("/ai/primecareer/", {
      method: "POST",
      body: JSON.stringify({ goal: careerGoal }),
    });
    setCareerResult(res);
  };

  const runGenerateQuestions = async () => {
    setQuestionsLoading(true);
    try {
      const res = await apiFetch<{
        questions: InterviewQuestion[];
        ai_source?: string;
      }>("/ai/primeinterview/questions/", {
        method: "POST",
        body: JSON.stringify({ role_title: interviewRole }),
      });
      setQuestions(res.questions);
      setInterviewAiSource(res.ai_source || "local");
      setActiveQuestion(0);
      setAnswerText("");
      setEvalResult(null);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Impossible de générer l'entretien.");
    } finally {
      setQuestionsLoading(false);
    }
  };

  const runEvaluateAnswer = async () => {
    if (!questions.length || !answerText.trim() || evalLoading) return;
    setEvalLoading(true);
    try {
      const current = questions[activeQuestion] || questions[0];
      const res = await apiFetch<Record<string, unknown>>("/ai/primeinterview/evaluate/", {
        method: "POST",
        body: JSON.stringify({
          question: current.gemini_question || current.question,
          answer: answerText,
          expected_points: current.expected_points,
        }),
      });
      setEvalResult(res);
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Impossible d'évaluer la réponse.");
    } finally {
      setEvalLoading(false);
    }
  };

  const currentQuestion = questions[activeQuestion] || questions[0] || null;
  const evalCriteria =
    (evalResult?.criteria as Record<string, number> | undefined) || {};
  const evalStar =
    (evalResult?.star_breakdown as
      | Record<string, { label: string; score: number; detected: boolean }>
      | undefined) || {};
  const evalStrengths = (evalResult?.strengths as string[] | undefined) || [];
  const evalImprovements = (evalResult?.improvements as string[] | undefined) || [];
  const evalOutline = (evalResult?.model_outline as string[] | undefined) || [];
  const criterionLabels: Record<string, string> = {
    clarte: "Clarté",
    structure_star: "Structure STAR",
    impact_concret: "Impact concret",
    pertinence: "Pertinence",
    appropriation: "Appropriation",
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
      <div className="space-banner">
        <p className="eyebrow">Espace personnel</p>
        <h1>Espace Candidat — {user.full_name}</h1>
        <p>{profile?.headline || "Complétez votre profil pour optimiser vos scores PrimeMatch."}</p>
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
          <Cpu size={14} /> Outils IA (CV & Lettre)
        </button>
        <button className={`tab-btn ${tab === "notifs" ? "active" : ""}`} onClick={() => setTab("notifs")}>
          <Bell size={14} /> Notifications ({unreadNotifications})
        </button>
        <button className={`tab-btn ${tab === "messages" ? "active" : ""}`} onClick={() => setTab("messages")}>
          <MessageSquare size={14} /> Messagerie
        </button>
        <Link className="tab-btn" href="/prime-crowd" style={{ textDecoration: "none" }}>
          PrimeCrowd
        </Link>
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
              <div style={{ fontSize: "0.84rem", fontWeight: 600, marginTop: "0.35rem" }}>
                {primematch.verdict}
                {typeof primematch.confidence === "number" && (
                  <span style={{ fontWeight: 400, color: "var(--text-muted)" }}>
                    {" "}• indice de confiance {primematch.confidence}%
                  </span>
                )}
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(120px, 1fr))", gap: "0.45rem", marginTop: "0.7rem" }}>
                {[
                  ["Compétences", primematch.breakdown.skills_score, primematch.weights.skills],
                  ["Expérience", primematch.breakdown.experience_score, primematch.weights.experience],
                  ["Localisation", primematch.breakdown.location_score, primematch.weights.location],
                ].map(([label, score, weight]) => (
                  <div key={String(label)}>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.74rem", color: "var(--text-muted)" }}>
                      <span>{label} ({weight}%)</span>
                      <span>{score}</span>
                    </div>
                    <div className="progress-track">
                      <div className="progress-fill" style={{ width: `${Math.max(0, Math.min(100, Number(score)))}%` }} />
                    </div>
                  </div>
                ))}
              </div>

              <div style={{ marginTop: "0.75rem", fontSize: "0.84rem" }}>
                <strong>Compétences correspondantes :</strong>{" "}
                {primematch.matched_skills.join(", ") || "Aucune détectée"}
              </div>
              {primematch.related_skills && primematch.related_skills.length > 0 && (
                <div style={{ fontSize: "0.84rem", color: "var(--text-muted)", marginTop: "0.25rem" }}>
                  <strong>Compétences transférables :</strong>{" "}
                  {primematch.related_skills.map((item) => `${item.candidate} → ${item.required}`).join(", ")}
                </div>
              )}
              {primematch.missing_skills.length > 0 && (
                <div style={{ fontSize: "0.84rem", color: "var(--text-muted)", marginTop: "0.25rem" }}>
                  <strong>À compléter :</strong> {primematch.missing_skills.join(", ")}
                </div>
              )}
              {primematch.advice && primematch.advice.length > 0 && (
                <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", marginTop: "0.45rem" }}>
                  💡 {primematch.advice[0]}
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
                  <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", flexWrap: "wrap" }}>
                    <span className="badge badge-blue">{app.status}</span>
                    {app.opportunity_detail.company?.owner?.id && (
                      <Link
                        href={`/messages?participant=${
                          app.opportunity_detail.company.owner.id
                        }&opportunity=${app.opportunity_detail.id}&name=${encodeURIComponent(
                          app.opportunity_detail.company.name
                        )}`}
                        className="btn btn-secondary btn-sm"
                      >
                        <MessageSquare size={14} /> Contacter
                      </Link>
                    )}
                  </div>
                </div>
                {(app.cv_file || app.extra_document) && (
                  <div style={{ marginTop: "0.6rem", display: "flex", flexWrap: "wrap", gap: "0.75rem", fontSize: "0.84rem" }}>
                    {app.cv_file && (
                      <a href={app.cv_file} target="_blank" rel="noreferrer" style={{ display: "inline-flex", alignItems: "center", gap: "0.3rem", color: "var(--primary)" }}>
                        <FileText size={14} /> CV joint
                      </a>
                    )}
                    {app.extra_document && (
                      <a href={app.extra_document} target="_blank" rel="noreferrer" style={{ display: "inline-flex", alignItems: "center", gap: "0.3rem", color: "var(--primary)" }}>
                        <Paperclip size={14} /> Pièce jointe
                      </a>
                    )}
                  </div>
                )}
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
        <div className="grid grid-2" style={{ alignItems: "start" }}>
          <form onSubmit={handleSaveProfile} className="card" style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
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

          <div className="card" style={{ display: "flex", flexDirection: "column", gap: "0.85rem" }}>
            <div>
              <h3 style={{ fontWeight: 700, display: "flex", alignItems: "center", gap: "0.45rem" }}>
                <Paperclip size={17} /> CV & pièces jointes
              </h3>
              <p style={{ fontSize: "0.86rem", color: "var(--text-muted)", marginTop: "0.3rem" }}>
                Ajoutez votre CV au profil : il sera réutilisé par PrimeCV et joint à vos candidatures.
              </p>
            </div>

            {profile.cv_file ? (
              <a href={profile.cv_file} target="_blank" rel="noreferrer" className="badge badge-green" style={{ alignSelf: "flex-start" }}>
                <FileText size={14} /> CV actuel
              </a>
            ) : (
              <p style={{ fontSize: "0.86rem", color: "var(--text-muted)" }}>Aucun CV enregistré.</p>
            )}

            <label className="label" htmlFor="profile-cv">
              {uploadingCv ? "Envoi en cours..." : "Remplacer / ajouter un CV (PDF, DOCX)"}
            </label>
            <div style={{ display: "flex", alignItems: "center", gap: "0.6rem" }}>
              <input
                id="profile-cv"
                type="file"
                accept=".pdf,.doc,.docx"
                disabled={uploadingCv}
                onChange={(e) => handleCvUpload(e.target.files?.[0] || null)}
              />
              <Upload size={16} color="var(--text-muted)" />
            </div>
            <p style={{ fontSize: "0.78rem", color: "var(--text-muted)" }}>
              Taille maximale et formats contrôlés par la plateforme. Vous pourrez aussi joindre un document
              complémentaire au moment de postuler.
            </p>
          </div>
        </div>
      )}

      {tab === "ai" && (
        <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
          <div className="tabs" style={{ marginBottom: 0 }}>
            <button className={`tab-btn ${aiTab === "cv" ? "active" : ""}`} onClick={() => setAiTab("cv")}>
              <FileText size={14} /> PrimeCV
            </button>
            <button className={`tab-btn ${aiTab === "letter" ? "active" : ""}`} onClick={() => setAiTab("letter")}>
              <Mail size={14} /> PrimeLettre
            </button>
            <button className={`tab-btn ${aiTab === "career" ? "active" : ""}`} onClick={() => setAiTab("career")}>
              <Sparkles size={14} /> PrimeCareer
            </button>
            <button className={`tab-btn ${aiTab === "interview" ? "active" : ""}`} onClick={() => setAiTab("interview")}>
              <Cpu size={14} /> PrimeInterview
            </button>
          </div>

          {aiTab === "cv" && (
            <PrimeCVWorkspace
              families={jobFamilies}
              cvTypes={cvTypes}
              cvStyles={cvStyles}
              opportunities={opportunities}
              profile={profile}
            />
          )}

          {aiTab === "letter" && (
            <PrimeCoverLetterWorkspace
              families={jobFamilies}
              opportunities={opportunities}
              profile={profile}
            />
          )}

          {aiTab === "career" && (
            <div className="card" style={{ display: "flex", flexDirection: "column", gap: "0.85rem", maxWidth: "640px" }}>
              <h3 style={{ fontWeight: 700 }}>PrimeCareer — Orientation</h3>
              <p style={{ fontSize: "0.86rem", color: "var(--text-muted)" }}>
                Comparez votre profil aux exigences du marché et identifiez les compétences à acquérir.
              </p>
              <input
                className="input"
                placeholder="Objectif métier (ex: Full-Stack, Data)"
                value={careerGoal}
                onChange={(e) => setCareerGoal(e.target.value)}
              />
              <button type="button" onClick={runPrimeCareer} className="btn btn-primary" style={{ alignSelf: "flex-start" }}>
                Analyser mon parcours
              </button>
              {careerResult && (
                <div style={{ fontSize: "0.86rem", background: "var(--surface-muted)", padding: "0.85rem", borderRadius: "12px" }}>
                  <div>
                    <strong>Compétences demandées à acquérir :</strong>{" "}
                    {(careerResult.priority_skills_to_learn as string[] | undefined)?.join(", ") || "Aucune lacune majeure"}
                  </div>
                  {(careerResult.recommended_tracks as Array<{ title: string; affinity_percent: number }> | undefined)
                    ?.slice(0, 3)
                    .map((t) => (
                      <div key={t.title} style={{ marginTop: "0.4rem" }}>
                        • {t.title} ({t.affinity_percent}% affinité)
                      </div>
                    ))}
                  {Boolean(careerResult.ai_coach) && (
                    <div style={{ marginTop: "0.7rem", borderTop: "1px solid var(--border)", paddingTop: "0.6rem" }}>
                      <strong>Conseil Gemini :</strong>
                      {(careerResult.ai_coach as { message?: string }).message && (
                        <p style={{ margin: "0.35rem 0 0" }}>
                          {(careerResult.ai_coach as { message?: string }).message}
                        </p>
                      )}
                      {((careerResult.ai_coach as { action_plan?: string[] }).action_plan || []).length > 0 && (
                        <ul style={{ margin: "0.35rem 0 0", paddingLeft: "1.1rem", display: "grid", gap: "0.25rem" }}>
                          {(careerResult.ai_coach as { action_plan?: string[] }).action_plan!.map((item) => (
                            <li key={item}>{item}</li>
                          ))}
                        </ul>
                      )}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {aiTab === "interview" && (
            <div className="card" style={{ display: "flex", flexDirection: "column", gap: "0.85rem", maxWidth: "780px" }}>
              <div>
                <h3 style={{ fontWeight: 700 }}>PrimeInterview — Entretien structuré</h3>
                <p style={{ fontSize: "0.82rem", color: "var(--muted)", marginTop: "0.25rem" }}>
                  Questions comportementales (méthode STAR) et techniques adaptées au métier, enrichies par Gemini.
                  Répondez à une question, puis recevez une grille d&apos;évaluation détaillée et une analyse IA personnalisée.
                </p>
              </div>
              <input
                className="input"
                value={interviewRole}
                onChange={(e) => setInterviewRole(e.target.value)}
                placeholder="Poste visé (ex. Community Manager)"
              />
              <div style={{ display: "flex", alignItems: "center", gap: "0.6rem", flexWrap: "wrap" }}>
                <button type="button" onClick={runGenerateQuestions} className="btn btn-primary" disabled={questionsLoading} style={{ alignSelf: "flex-start" }}>
                  {questionsLoading ? "Préparation par Gemini..." : "Générer mon entretien"}
                </button>
                {interviewAiSource && (
                  <span className="badge" style={{ background: interviewAiSource === "gemini" ? "var(--primary-soft)" : "transparent", color: interviewAiSource === "gemini" ? "var(--primary)" : "var(--muted)" }}>
                    {interviewAiSource === "gemini" ? "IA Gemini active" : "Moteur local (IA non connectée)"}
                  </span>
                )}
              </div>

              {questions.length > 0 && (
                <>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem" }}>
                    {questions.map((q, index) => (
                      <button
                        key={q.id}
                        type="button"
                        onClick={() => {
                          setActiveQuestion(index);
                          setEvalResult(null);
                        }}
                        className="badge"
                        style={{
                          cursor: "pointer",
                          border: `1px solid ${index === activeQuestion ? "var(--primary)" : "var(--border)"}`,
                          background: index === activeQuestion ? "var(--primary-soft)" : "transparent",
                        }}
                      >
                        {index + 1}. {q.category}
                      </button>
                    ))}
                  </div>

                  {currentQuestion && (
                    <div style={{ display: "flex", flexDirection: "column", gap: "0.55rem" }}>
                      <div style={{ fontSize: "0.95rem", fontWeight: 600 }}>{currentQuestion.gemini_question || currentQuestion.question}</div>
                      {currentQuestion.gemini_question && (
                        <div style={{ fontSize: "0.78rem", color: "var(--muted)" }}>
                          Question de base : {currentQuestion.question}
                        </div>
                      )}
                      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem", fontSize: "0.75rem", color: "var(--muted)" }}>
                        {currentQuestion.competency && <span className="badge">Compétence : {currentQuestion.competency}</span>}
                        {(currentQuestion.gemini_star_focus || currentQuestion.star_focus) && (
                          <span className="badge">STAR : {currentQuestion.gemini_star_focus || currentQuestion.star_focus}</span>
                        )}
                        {currentQuestion.target_seconds && <span className="badge">≈ {Math.round(currentQuestion.target_seconds / 60)} min</span>}
                        {currentQuestion.difficulty && <span className="badge">Difficulté : {currentQuestion.difficulty}</span>}
                      </div>
                      <div style={{ fontSize: "0.82rem", color: "var(--muted)" }}>
                        <strong>Points attendus :</strong> {currentQuestion.expected_points.join(" · ")}
                      </div>
                      {currentQuestion.gemini_tip && (
                        <div style={{ fontSize: "0.83rem", background: "var(--primary-soft)", color: "var(--text)", padding: "0.6rem 0.75rem", borderRadius: "10px" }}>
                          <strong style={{ color: "var(--primary)" }}>Conseil Gemini : </strong>
                          {currentQuestion.gemini_tip}
                          {currentQuestion.gemini_follow_up ? (
                            <div style={{ marginTop: "0.3rem", fontSize: "0.78rem", color: "var(--muted)" }}>
                              <strong>Relance probable :</strong> {currentQuestion.gemini_follow_up}
                            </div>
                          ) : null}
                        </div>
                      )}
                      {!currentQuestion.gemini_tip && currentQuestion.answer_tips && (
                        <ul style={{ fontSize: "0.8rem", color: "var(--muted)", paddingLeft: "1.1rem", display: "flex", flexDirection: "column", gap: "0.2rem" }}>
                          {(Array.isArray(currentQuestion.answer_tips) ? currentQuestion.answer_tips : [currentQuestion.answer_tips]).map((tip) => (
                            <li key={tip}>{tip}</li>
                          ))}
                        </ul>
                      )}
                      <textarea
                        className="textarea"
                        rows={5}
                        placeholder="Rédigez votre réponse (Situation, Tâche, Action, Résultat)..."
                        value={answerText}
                        onChange={(e) => setAnswerText(e.target.value)}
                      />
                      <button type="button" onClick={runEvaluateAnswer} className="btn btn-accent" disabled={evalLoading || !answerText.trim()} style={{ alignSelf: "flex-start" }}>
                        {evalLoading ? "Analyse Gemini de votre réponse..." : "Évaluer ma réponse"}
                      </button>
                    </div>
                  )}
                </>
              )}

              {evalResult && (
                <div style={{ display: "flex", flexDirection: "column", gap: "0.7rem", background: "var(--accent-soft)", padding: "0.95rem", borderRadius: "12px" }}>
                  <div style={{ display: "flex", alignItems: "baseline", gap: "0.5rem", flexWrap: "wrap" }}>
                    <strong style={{ fontSize: "1.35rem" }}>{String(evalResult.overall_score)}/100</strong>
                    <span style={{ fontSize: "0.85rem", fontWeight: 600 }}>{String(evalResult.score_label || "")}</span>
                  </div>

                  <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))", gap: "0.5rem" }}>
                    {Object.entries(evalCriteria).map(([key, value]) => (
                      <div key={key}>
                        <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.76rem", color: "var(--muted)" }}>
                          <span>{criterionLabels[key] || key}</span>
                          <span>{value}</span>
                        </div>
                        <div className="progress-track">
                          <div className="progress-fill" style={{ width: `${Math.max(0, Math.min(100, Number(value)))}%` }} />
                        </div>
                      </div>
                    ))}
                  </div>

                  {Object.keys(evalStar).length > 0 && (
                    <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem" }}>
                      {Object.entries(evalStar).map(([key, value]) => (
                        <span key={key} className="badge" style={{ opacity: value.detected ? 1 : 0.6 }}>
                          {value.detected ? "✓" : "○"} {value.label}
                        </span>
                      ))}
                    </div>
                  )}

                  {(evalResult.feedback as string[] | undefined)?.length ? (
                    <div style={{ fontSize: "0.84rem" }}>
                      {(evalResult.feedback as string[]).map((line) => (
                        <div key={line}>{line}</div>
                      ))}
                    </div>
                  ) : null}

                  {evalStrengths.length > 0 && (
                    <div style={{ fontSize: "0.82rem" }}>
                      <strong>Points forts</strong>
                      <ul style={{ paddingLeft: "1.1rem", color: "var(--muted)" }}>
                        {evalStrengths.map((item) => (
                          <li key={item}>{item}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {evalImprovements.length > 0 && (
                    <div style={{ fontSize: "0.82rem" }}>
                      <strong>À améliorer</strong>
                      <ul style={{ paddingLeft: "1.1rem", color: "var(--muted)" }}>
                        {evalImprovements.map((item) => (
                          <li key={item}>{item}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {(() => {
                    const review = evalResult.ai_review as InterviewAiReview | undefined;
                    if (!review) return null;
                    return (
                      <div style={{ display: "flex", flexDirection: "column", gap: "0.6rem", background: "var(--surface, #fff)", border: "1px solid var(--primary)", borderRadius: "12px", padding: "0.85rem" }}>
                        <span className="badge" style={{ alignSelf: "flex-start", background: "var(--primary-soft)", color: "var(--primary)" }}>
                          Analyse personnalisée Gemini
                        </span>
                        {review.personalized_feedback && (
                          <p style={{ margin: 0, fontSize: "0.86rem", lineHeight: 1.5 }}>{review.personalized_feedback}</p>
                        )}
                        {review.model_answer && (
                          <div style={{ fontSize: "0.84rem" }}>
                            <strong>Exemple de réponse STAR améliorée (à partir de tes faits) :</strong>
                            <p style={{ margin: "0.3rem 0 0", color: "var(--text-muted)", lineHeight: 1.55 }}>{review.model_answer}</p>
                          </div>
                        )}
                        {review.follow_up_question && (
                          <div style={{ fontSize: "0.83rem" }}>
                            <strong>Question de relance du recruteur :</strong>{" "}
                            <span style={{ color: "var(--text-muted)" }}>{review.follow_up_question}</span>
                          </div>
                        )}
                      </div>
                    );
                  })()}

                  {evalOutline.length > 0 && (
                    <div style={{ fontSize: "0.82rem" }}>
                      <strong>Plan de réponse modèle</strong>
                      <ol style={{ paddingLeft: "1.1rem", color: "var(--muted)" }}>
                        {evalOutline.map((item) => (
                          <li key={item}>{item}</li>
                        ))}
                      </ol>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {tab === "notifs" && (
        <NotificationList
          onUnreadChange={setUnreadNotifications}
          emptyLabel="Aucune notification : vos alertes de candidature et de messagerie apparaîtront ici."
        />
      )}

      {tab === "messages" && <MessagingWorkspace />}
    </div>
  );
}

export default function CandidateWorkspacePage() {
  return (
    <Suspense fallback={<div className="container" style={{ paddingTop: "2rem" }}>Chargement...</div>}>
      <CandidateWorkspaceInner />
    </Suspense>
  );
}
