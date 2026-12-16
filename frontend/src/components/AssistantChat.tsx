"use client";

import Link from "next/link";
import { RotateCcw, Send } from "lucide-react";
import { FormEvent, useEffect, useRef, useState } from "react";
import { useAuth } from "@/context/AuthContext";
import { apiFetch } from "@/lib/api";

interface AssistantResponse {
  role: string;
  answer: string;
  tips?: string[];
  next_actions?: Array<{ label: string; href: string }>;
}

interface ChatMessage {
  id: number;
  author: "user" | "assistant";
  text: string;
  tips?: string[];
  actions?: Array<{ label: string; href: string }>;
}

const QUICK_PROMPTS_BY_ROLE: Record<string, string[]> = {
  VISITEUR: [
    "Comment postuler à une offre ?",
    "Comment créer mon compte ?",
    "Comment utiliser PrimeSearch pour trouver une offre ?",
    "Comment développer ma confiance en moi ?",
    "Comment mieux gérer mon temps ?",
  ],
  CANDIDAT: [
    "Comment améliorer mon score PrimeMatch ?",
    "Comment améliorer mon CV ?",
    "Quel métier me convient ?",
    "Comment bien préparer un entretien ?",
    "Comment rester motivé dans ma recherche ?",
  ],
  RECRUTEUR: [
    "Comment attirer plus de bons candidats ?",
    "Comment utiliser PrimeMatch pour trier ?",
    "Comment publier une offre ?",
    "Comment rendre mon entreprise plus attractive ?",
    "Comment gérer un conflit dans mon équipe ?",
  ],
  PRESTATAIRE: [
    "Comment fixer mes tarifs en FCFA ?",
    "Comment décrocher plus de demandes ?",
    "Comment rendre mon profil prestataire plus attractif ?",
    "Comment mieux gérer mon temps ?",
  ],
  ADMIN: [
    "Quelles priorités de modération traiter ?",
    "Comment vérifier une entreprise ?",
    "Comment améliorer mon organisation ?",
  ],
};

const WELCOME_TIPS = [
  "Écrivez votre question ci-dessous ou choisissez un sujet rapide.",
  "Je couvre Prime Job et le développement personnel : offres, CV, entretiens, messagerie, services, objectifs, habitudes, motivation, confiance en soi, gestion du temps, émotions et prise de parole.",
];

export function AssistantChat() {
  const { user } = useAuth();
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [showTips, setShowTips] = useState(true);

  const inputRef = useRef<HTMLInputElement>(null);
  const threadRef = useRef<HTMLDivElement>(null);
  const nextId = useRef(1);

  const roleKey = user?.role || "VISITEUR";
  const prompts = QUICK_PROMPTS_BY_ROLE[roleKey] || QUICK_PROMPTS_BY_ROLE.VISITEUR;

  const makeId = () => nextId.current++;

  const welcomeMessage = (): ChatMessage => ({
    id: makeId(),
    author: "assistant",
    text:
      `Bonjour${user?.first_name ? " " + user.first_name : ""} ! Je suis PrimeAssistant, votre conseiller Prime Job. ` +
      "Vous êtes dans votre espace conversation : posez votre question, je vous réponds avec des conseils concrets " +
      "et des étapes à appliquer. Emploi et stages, CV et lettres, entretiens, messagerie, services et " +
      "développement personnel : je vous guide pas à pas sur Prime Job.",
    tips: WELCOME_TIPS,
    actions: [
      { label: "Explorer les offres & stages", href: "/opportunites" },
      { label: "Découvrir les services", href: "/services" },
    ],
  });

  useEffect(() => {
    setMessages((prev) => (prev.length ? prev : [welcomeMessage()]));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const node = threadRef.current;
    if (!node) return;
    node.scrollTo({ top: node.scrollHeight, behavior: "smooth" });
  }, [messages, loading]);

  const resetConversation = () => {
    setLoading(false);
    setQuestion("");
    setMessages([welcomeMessage()]);
    inputRef.current?.focus({ preventScroll: true });
  };

  const askAssistant = async (raw: string) => {
    const q = raw.trim();
    if (!q || loading) return;

    setMessages((prev) => [...prev, { id: makeId(), author: "user", text: q }]);
    setLoading(true);

    try {
      const res = await apiFetch<AssistantResponse>("/ai/assistant/", {
        method: "POST",
        body: JSON.stringify({ question: q }),
      });
      setMessages((prev) => [
        ...prev,
        {
          id: makeId(),
          author: "assistant",
          text: res.answer || "Je n'ai pas pu formuler de réponse. Reformulez votre question.",
          tips: res.tips,
          actions: res.next_actions,
        },
      ]);
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          id: makeId(),
          author: "assistant",
          text:
            "Assistant temporairement indisponible. Réessayez dans quelques instants ou explorez les offres et services depuis le menu.",
          tips: ["Vérifiez votre connexion : l'assistant a besoin du service Prime Job pour répondre."],
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (!question.trim()) return;
    askAssistant(question);
    setQuestion("");
  };

  return (
    <section className="assistant-page" aria-label="Espace conversation PrimeAssistant">
      <div className="assistant-shell card">
        <header className="assistant-header">
          <div style={{ display: "flex", alignItems: "center", gap: "0.65rem" }}>
            <img src="/logo.png" alt="Prime Job" className="brand-logo" style={{ height: "34px" }} />
            <div>
              <div style={{ fontWeight: 800, fontSize: "1rem" }}>PrimeAssistant IA</div>
              <div style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>
                Espace conversation · {roleKey}
              </div>
            </div>
          </div>
          <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
            <button
              type="button"
              onClick={() => setShowTips((v) => !v)}
              className="btn btn-secondary btn-sm"
              aria-pressed={showTips}
              aria-label={showTips ? "Masquer les conseils et orientations" : "Afficher les conseils et orientations"}
            >
              {showTips ? "Masquer conseils" : "Afficher conseils"}
            </button>
            <button
              type="button"
              onClick={resetConversation}
              className="btn btn-secondary btn-sm"
              aria-label="Recommencer la conversation"
            >
              <RotateCcw size={14} /> <span className="assistant-reset-label">Nouvelle conversation</span>
            </button>
          </div>
        </header>

        <div className="assistant-thread" ref={threadRef} aria-live="polite">
          {messages.map((message) => (
            <div
              key={message.id}
              className={`assistant-msg ${message.author === "user" ? "assistant-msg-user" : "assistant-msg-bot"}`}
            >
              <div className="assistant-bubble">{message.text}</div>

              {message.author === "assistant" && showTips && message.tips && message.tips.length > 0 && (
                <div className="assistant-tips">
                  <div className="assistant-tips-label">Conseils & orientations</div>
                  {message.tips.map((tip, idx) => (
                    <div key={idx} className="assistant-tip">
                      {tip}
                    </div>
                  ))}
                </div>
              )}

              {message.author === "assistant" && message.actions && message.actions.length > 0 && (
                <div className="assistant-actions">
                  {message.actions.map((action) => (
                    <Link key={action.label} href={action.href} className="badge badge-blue">
                      {action.label} →
                    </Link>
                  ))}
                </div>
              )}
            </div>
          ))}

          {loading && (
            <div className="assistant-msg assistant-msg-bot">
              <div className="assistant-bubble assistant-typing" aria-label="PrimeAssistant rédige">
                <span />
                <span />
                <span />
              </div>
            </div>
          )}
        </div>

        <div className="assistant-suggestions">
          <div className="assistant-suggestions-label">Sujets rapides</div>
          <div className="assistant-suggestions-list">
            {prompts.map((prompt) => (
              <button
                key={prompt}
                type="button"
                className="badge badge-gray"
                onClick={() => askAssistant(prompt)}
                disabled={loading}
              >
                {prompt}
              </button>
            ))}
          </div>
        </div>

        <form onSubmit={handleSubmit} className="assistant-form">
          <input
            ref={inputRef}
            className="input"
            placeholder="Posez votre question à PrimeAssistant..."
            aria-label="Votre question à PrimeAssistant"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            disabled={loading}
          />
          <button
            type="submit"
            className="btn btn-primary btn-sm"
            disabled={loading || !question.trim()}
            aria-label="Envoyer la question"
          >
            <Send size={15} />
          </button>
        </form>
      </div>
    </section>
  );
}
