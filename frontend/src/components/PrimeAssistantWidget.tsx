"use client";

import Link from "next/link";
import { Send, X } from "lucide-react";
import { FormEvent, useState } from "react";
import { useAuth } from "@/context/AuthContext";
import { apiFetch } from "@/lib/api";

interface AssistantResponse {
  role: string;
  answer: string;
  tips?: string[];
  next_actions?: Array<{ label: string; href: string }>;
}

const QUICK_PROMPTS_BY_ROLE: Record<string, string[]> = {
  VISITEUR: [
    "Comment postuler à une offre ?",
    "Comment créer mon compte ?",
    "Je cherche un stage en informatique à Douala",
    "Comment optimiser mon profil LinkedIn ?",
  ],
  CANDIDAT: [
    "Comment améliorer mon score PrimeMatch ?",
    "Comment améliorer mon CV ?",
    "Quel métier me convient ?",
    "Comment optimiser mon profil LinkedIn ?",
  ],
  RECRUTEUR: [
    "Comment attirer plus de bons candidats ?",
    "Comment utiliser PrimeMatch pour trier ?",
    "Comment publier une offre ?",
    "Comment recruter efficacement sur LinkedIn ?",
  ],
  PRESTATAIRE: [
    "Comment fixer mes tarifs en FCFA ?",
    "Comment décrocher plus de demandes ?",
    "Comment développer ma visibilité sur LinkedIn ?",
  ],
  ADMIN: [
    "Quelles priorités de modération traiter ?",
    "Comment vérifier une entreprise ?",
  ],
};

export function PrimeAssistantWidget() {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [reply, setReply] = useState<AssistantResponse | null>(null);

  const roleKey = user?.role || "VISITEUR";
  const prompts = QUICK_PROMPTS_BY_ROLE[roleKey] || QUICK_PROMPTS_BY_ROLE.VISITEUR;

  const askAssistant = async (q: string) => {
    setLoading(true);
    try {
      const res = await apiFetch<AssistantResponse>("/ai/assistant/", {
        method: "POST",
        body: JSON.stringify({ question: q }),
      });
      setReply(res);
    } catch {
      setReply({
        role: roleKey,
        answer:
          "Assistant temporairement indisponible. Réessayez dans quelques instants ou explorez les offres et services depuis le menu.",
        tips: [
          "Lancez le serveur backend Django pour activer les diagnostics en temps réel.",
        ],
      });
    } finally {
      setLoading(false);
    }
  };

  const handleOpen = () => {
    setOpen(true);
    if (!reply) {
      askAssistant("");
    }
  };

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (!question.trim()) return;
    askAssistant(question.trim());
    setQuestion("");
  };

  return (
    <>
      <button
        type="button"
        onClick={handleOpen}
        className="assistant-fab"
        aria-label="Ouvrir PrimeAssistant IA"
      >
        <img src="/logo.png" alt="" className="assistant-fab-logo" />
        <span>PrimeAssistant IA</span>
      </button>

      {open && (
        <div className="assistant-drawer card">
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              paddingBottom: "0.75rem",
              borderBottom: "1px solid var(--border)",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <img src="/logo.png" alt="" className="brand-logo" style={{ height: "28px" }} />
              <div>
                <div style={{ fontWeight: 800, fontSize: "0.95rem" }}>PrimeAssistant IA</div>
                <div style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
                  Conseiller profil : {roleKey}
                </div>
              </div>
            </div>
            <button type="button" onClick={() => setOpen(false)} className="btn btn-secondary btn-sm">
              <X size={15} />
            </button>
          </div>

          <div style={{ marginTop: "0.85rem", maxHeight: "340px", overflowY: "auto", display: "flex", flexDirection: "column", gap: "0.75rem" }}>
            {loading && <div style={{ fontSize: "0.88rem", color: "var(--text-muted)" }}>Analyse de votre profil...</div>}

            {reply && (
              <>
                <div
                  style={{
                    background: "var(--primary-soft)",
                    padding: "0.8rem",
                    borderRadius: "12px",
                    fontSize: "0.88rem",
                    lineHeight: 1.5,
                  }}
                >
                  {reply.answer}
                </div>

                {reply.tips && reply.tips.length > 0 && (
                  <div style={{ display: "flex", flexDirection: "column", gap: "0.4rem" }}>
                    <div style={{ fontSize: "0.8rem", fontWeight: 700, color: "var(--text-muted)" }}>
                      Conseils & Orientations :
                    </div>
                    {reply.tips.map((tip, idx) => (
                      <div
                        key={idx}
                        style={{
                          fontSize: "0.84rem",
                          padding: "0.55rem 0.7rem",
                          background: "var(--surface-muted)",
                          borderRadius: "10px",
                          borderLeft: "3px solid var(--accent)",
                        }}
                      >
                        {tip}
                      </div>
                    ))}
                  </div>
                )}

                {reply.next_actions && reply.next_actions.length > 0 && (
                  <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem" }}>
                    {reply.next_actions.map((act) => (
                      <Link
                        key={act.label}
                        href={act.href}
                        onClick={() => setOpen(false)}
                        className="badge badge-blue"
                      >
                        {act.label} →
                      </Link>
                    ))}
                  </div>
                )}
              </>
            )}

            <div style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem" }}>
              {prompts.map((p) => (
                <button
                  key={p}
                  type="button"
                  className="badge badge-gray"
                  style={{ border: "none", cursor: "pointer" }}
                  onClick={() => askAssistant(p)}
                >
                  {p}
                </button>
              ))}
            </div>
          </div>

          <form onSubmit={handleSubmit} style={{ display: "flex", gap: "0.5rem", marginTop: "0.85rem" }}>
            <input
              className="input"
              placeholder="Posez une question à votre conseiller IA..."
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
            />
            <button type="submit" className="btn btn-primary btn-sm" disabled={loading}>
              <Send size={15} />
            </button>
          </form>
        </div>
      )}
    </>
  );
}
