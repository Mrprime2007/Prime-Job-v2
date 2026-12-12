"use client";

import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import {
  Loader2,
  MessageSquare,
  Paperclip,
  RefreshCw,
  Send,
  Smartphone,
  X,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { apiFetch } from "@/lib/api";
import { ChatMessage, ConversationItem, PaginatedResponse } from "@/types";
import { formatPhoneDisplay, whatsappHref } from "@/lib/whatsapp";
import { MessageText } from "./MessageText";

export interface ChatTarget {
  participantId: number;
  participantName?: string;
  participantPhone?: string;
  opportunityId?: number;
  opportunityTitle?: string;
  message?: string;
}

interface MessagingWorkspaceProps {
  target?: ChatTarget | null;
  onTargetHandled?: () => void;
}

function formatWhen(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  const now = new Date();
  const sameDay = date.toDateString() === now.toDateString();
  if (sameDay) {
    return new Intl.DateTimeFormat("fr-FR", { hour: "2-digit", minute: "2-digit" }).format(date);
  }
  return new Intl.DateTimeFormat("fr-FR", { day: "2-digit", month: "short" }).format(date);
}

function displayName(user: ConversationItem["other_participant"]): string {
  if (!user) return "Conversation";
  return user.full_name || [user.first_name, user.last_name].filter(Boolean).join(" ") || user.email;
}

export function MessagingWorkspace({ target, onTargetHandled }: MessagingWorkspaceProps) {
  const { user } = useAuth();
  const [conversations, setConversations] = useState<ConversationItem[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [draft, setDraft] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [loadingList, setLoadingList] = useState(true);
  const [loadingThread, setLoadingThread] = useState(false);
  const [sending, setSending] = useState(false);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const requestsRef = useRef<Map<string, Promise<ConversationItem>>>(new Map());
  const messagesRef = useRef<HTMLDivElement | null>(null);
  const fileRef = useRef<HTMLInputElement | null>(null);

  const loadConversations = useCallback(async () => {
    try {
      const res = await apiFetch<PaginatedResponse<ConversationItem>>(
        "/messaging/conversations/"
      );
      setConversations(res.results);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Messagerie indisponible.");
    } finally {
      setLoadingList(false);
    }
  }, []);

  useEffect(() => {
    loadConversations();
    const timer = setInterval(() => {
      if (typeof document !== "undefined" && document.visibilityState === "visible") {
        loadConversations();
      }
    }, 15000);
    return () => clearInterval(timer);
  }, [loadConversations]);

  // Ouverture d'une conversation depuis une offre ou une candidature.
  useEffect(() => {
    if (!target) return;
    const key = `${target.participantId}-${target.opportunityId ?? ""}-${target.message ?? ""}`;

    let active = true;
    setStarting(true);
    setError(null);

    let request = requestsRef.current.get(key);
    if (!request) {
      const payload: Record<string, unknown> = { participant_id: target.participantId };
      if (target.opportunityId) payload.opportunity_id = target.opportunityId;
      if (target.message) payload.message = target.message;

      request = apiFetch<ConversationItem>("/messaging/conversations/", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      requestsRef.current.set(key, request);
      // La requête est partagée entre les exécutions d'effet (React StrictMode) :
      // on la retire une fois terminée, sans laisser de rejet non géré.
      request.then(
        () => requestsRef.current.delete(key),
        () => requestsRef.current.delete(key)
      );
    }

    request
      .then((conversation) => {
        if (!active) return;
        setConversations((prev) => {
          const others = prev.filter((item) => item.id !== conversation.id);
          return [conversation, ...others];
        });
        setSelectedId(conversation.id);
        onTargetHandled?.();
      })
      .catch((err) => {
        if (active) {
          setError(err instanceof Error ? err.message : "Impossible d'ouvrir la conversation.");
        }
      })
      .finally(() => {
        if (active) setStarting(false);
      });

    return () => {
      active = false;
    };
  }, [target, onTargetHandled]);

  useEffect(() => {
    if (!selectedId) {
      setMessages([]);
      return;
    }

    let active = true;
    setLoadingThread(true);

    const fetchMessages = async (markRead: boolean) => {
      try {
        const res = await apiFetch<ChatMessage[]>(
          `/messaging/conversations/${selectedId}/messages/`
        );
        if (!active) return;
        setMessages(res);
        if (markRead && res.some((message) => !message.is_mine && !message.read_at)) {
          await apiFetch(`/messaging/conversations/${selectedId}/read/`, { method: "POST" });
          setConversations((prev) =>
            prev.map((item) => (item.id === selectedId ? { ...item, unread_count: 0 } : item))
          );
        }
      } catch (err) {
        if (active) {
          setError(err instanceof Error ? err.message : "Impossible de charger la conversation.");
        }
      } finally {
        if (active) setLoadingThread(false);
      }
    };

    fetchMessages(true);
    const timer = setInterval(() => {
      if (typeof document !== "undefined" && document.visibilityState === "visible") {
        fetchMessages(false);
      }
    }, 6000);

    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [selectedId]);

  useEffect(() => {
    const node = messagesRef.current;
    if (node) node.scrollTop = node.scrollHeight;
  }, [messages]);

  const selected = conversations.find((item) => item.id === selectedId) || null;

  const handleSend = async (event?: FormEvent) => {
    event?.preventDefault();
    if (!selectedId || sending) return;
    const body = draft.trim();
    if (!body && !file) return;

    setSending(true);
    setError(null);
    try {
      const formData = new FormData();
      if (body) formData.append("body", body);
      if (file) formData.append("attachment", file);
      const message = await apiFetch<ChatMessage>(
        `/messaging/conversations/${selectedId}/messages/`,
        { method: "POST", body: formData }
      );
      setMessages((prev) => [...prev, message]);
      setDraft("");
      setFile(null);
      if (fileRef.current) fileRef.current.value = "";
      loadConversations();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Envoi impossible.");
    } finally {
      setSending(false);
    }
  };

  const shareWhatsApp = () => {
    if (!user?.phone) {
      setError("Ajoutez un numéro de téléphone dans votre profil pour le partager.");
      return;
    }
    setDraft((prev) => (prev ? `${prev}\nMon WhatsApp : ${user.phone}` : `Mon WhatsApp : ${user.phone}`));
  };

  return (
    <div className="chat-shell">
      <aside className="chat-sidebar" aria-label="Conversations">
        <div className="chat-sidebar-head">
          <MessageSquare size={16} aria-hidden="true" />
          <strong>Mes conversations</strong>
          {conversations.length > 0 && <span className="badge badge-gray">{conversations.length}</span>}
        </div>

        {loadingList ? (
          <p className="chat-muted">Chargement…</p>
        ) : error && conversations.length === 0 ? (
          <div className="chat-muted chat-retry">
            <p>Impossible de charger vos conversations.</p>
            <button type="button" className="btn btn-secondary btn-sm" onClick={loadConversations}>
              <RefreshCw size={13} /> Réessayer
            </button>
          </div>
        ) : conversations.length === 0 ? (
          <p className="chat-muted">
            Aucune conversation. Contactez une entreprise depuis une offre ou un candidat depuis
            une candidature.
          </p>
        ) : (
          <ul className="chat-list">
            {conversations.map((conversation) => (
              <li key={conversation.id}>
                <button
                  type="button"
                  className={`chat-item ${conversation.id === selectedId ? "active" : ""}`}
                  onClick={() => setSelectedId(conversation.id)}
                >
                  <span className="chat-avatar" aria-hidden="true">
                    {displayName(conversation.other_participant).charAt(0).toUpperCase()}
                  </span>
                  <span className="chat-item-body">
                    <span className="chat-item-top">
                      <strong>{displayName(conversation.other_participant)}</strong>
                      <time>{formatWhen(conversation.last_message_at)}</time>
                    </span>
                    <span className="chat-preview">
                      {conversation.last_message?.attachment
                        ? "📎 Pièce jointe"
                        : conversation.last_message?.body || "Nouvelle conversation"}
                    </span>
                    {conversation.opportunity_title && (
                      <span className="chat-context">Offre : {conversation.opportunity_title}</span>
                    )}
                  </span>
                  {conversation.unread_count > 0 && (
                    <span className="chat-unread">{conversation.unread_count}</span>
                  )}
                </button>
              </li>
            ))}
          </ul>
        )}
      </aside>

      <section className="chat-main" aria-label="Discussion">
        {!selected ? (
          <div className="chat-empty">
            <MessageSquare size={34} aria-hidden="true" />
            <h2>Votre messagerie Prime Job</h2>
            <p>
              Échangez directement avec les entreprises, recruteurs et candidats. Les numéros
              WhatsApp envoyés deviennent automatiquement des liens cliquables.
            </p>
          </div>
        ) : (
          <>
            <header className="chat-header">
              <div>
                <strong>{displayName(selected.other_participant)}</strong>
                <div className="chat-header-meta">
                  {selected.other_participant?.role === "RECRUTEUR"
                    ? "Entreprise / Recruteur"
                    : selected.other_participant?.role === "PRESTATAIRE"
                    ? "Prestataire de services"
                    : "Candidat"}
                  {selected.opportunity_title ? ` · ${selected.opportunity_title}` : ""}
                </div>
              </div>
              {selected.other_participant?.phone && (
                <a
                  href={whatsappHref(selected.other_participant.phone)}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="btn btn-secondary btn-sm"
                  title="Discuter sur WhatsApp"
                >
                  <Smartphone size={14} />
                  <span className="hide-mobile">
                    {formatPhoneDisplay(selected.other_participant.phone)}
                  </span>
                </a>
              )}
            </header>

            <div className="chat-messages" ref={messagesRef}>
              {loadingThread && messages.length === 0 ? (
                <p className="chat-muted">Chargement des messages…</p>
              ) : messages.length === 0 ? (
                <p className="chat-muted">
                  Démarrez la discussion : présentez votre besoin ou votre profil en quelques
                  lignes.
                </p>
              ) : (
                messages.map((message) => (
                  <div
                    key={message.id}
                    className={`chat-bubble-row ${message.is_mine ? "mine" : "theirs"}`}
                  >
                    <div className="chat-bubble">
                      {message.body && (
                        <p>
                          <MessageText body={message.body} />
                        </p>
                      )}
                      {message.attachment && (
                        <a
                          href={message.attachment}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="chat-attachment"
                        >
                          <Paperclip size={13} /> Pièce jointe
                        </a>
                      )}
                      <time>{formatWhen(message.created_at)}</time>
                    </div>
                  </div>
                ))
              )}
            </div>

            <form className="chat-composer" onSubmit={handleSend}>
              <textarea
                className="textarea chat-input"
                rows={2}
                placeholder="Écrivez votre message… (Entrée pour envoyer, Maj+Entrée pour un retour à la ligne)"
                value={draft}
                onChange={(event) => setDraft(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter" && !event.shiftKey) {
                    event.preventDefault();
                    handleSend();
                  }
                }}
                aria-label="Votre message"
              />
              <div className="chat-composer-actions">
                <label className="chat-file" title="Joindre un document">
                  <Paperclip size={16} />
                  <input
                    ref={fileRef}
                    type="file"
                    accept=".pdf,.doc,.docx"
                    onChange={(event) => setFile(event.target.files?.[0] || null)}
                  />
                  <span>{file ? file.name : "Joindre"}</span>
                </label>
                <button
                  type="button"
                  className="btn btn-secondary btn-sm"
                  onClick={shareWhatsApp}
                  title="Insérer mon numéro WhatsApp (lien cliquable)"
                >
                  <Smartphone size={14} /> Mon WhatsApp
                </button>
                <button type="submit" className="btn btn-primary btn-sm" disabled={sending}>
                  {sending ? <Loader2 size={14} className="spin" /> : <Send size={14} />}
                  Envoyer
                </button>
              </div>
            </form>

            {file && (
              <button type="button" className="chat-file-chip" onClick={() => setFile(null)}>
                <Paperclip size={12} /> {file.name} <X size={12} />
              </button>
            )}
          </>
        )}

        {error && (
          <div className="chat-error" role="alert">
            <span>{error}</span>
            <button type="button" className="btn btn-secondary btn-sm" onClick={loadConversations}>
              <RefreshCw size={13} /> Réessayer
            </button>
          </div>
        )}
        {starting && <p className="chat-muted">Ouverture de la conversation…</p>}
      </section>
    </div>
  );
}
