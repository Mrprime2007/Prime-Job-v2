"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useMemo } from "react";
import { useAuth } from "@/context/AuthContext";
import { ChatTarget, MessagingWorkspace } from "@/components/messaging/MessagingWorkspace";

function MessagesContent() {
  const { user, loading } = useAuth();
  const searchParams = useSearchParams();

  const target = useMemo<ChatTarget | null>(() => {
    const participantId = Number(searchParams.get("participant") || 0);
    if (!participantId) return null;
    const opportunityId = Number(searchParams.get("opportunity") || 0);
    return {
      participantId,
      participantName: searchParams.get("name") || undefined,
      opportunityId: opportunityId || undefined,
      message: searchParams.get("message") || undefined,
    };
  }, [searchParams]);

  const handleTarget = useCallback(() => {
    // Le composant a déjà mémorisé la cible : rien d'autre à faire ici.
  }, []);

  if (loading) {
    return (
      <div className="container" style={{ paddingTop: "2rem" }}>
        <div className="card">Chargement de la messagerie…</div>
      </div>
    );
  }

  if (!user) {
    return (
      <div className="container" style={{ paddingTop: "2rem", maxWidth: "720px" }}>
        <div className="card" style={{ textAlign: "center" }}>
          <h1 style={{ fontSize: "1.35rem", fontWeight: 800, marginBottom: "0.5rem" }}>
            Messagerie Prime Job
          </h1>
          <p style={{ color: "var(--text-muted)", marginBottom: "1rem" }}>
            Connectez-vous pour échanger avec les entreprises, recruteurs et candidats.
          </p>
          <Link href="/connexion" className="btn btn-primary">
            Se connecter
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="container" style={{ paddingTop: "1.75rem", paddingBottom: "2rem" }}>
      <div className="chat-page-head">
        <div>
          <h1 style={{ fontSize: "1.5rem", fontWeight: 800 }}>Messagerie</h1>
          <p style={{ color: "var(--text-muted)", fontSize: "0.92rem" }}>
            Discussions privées entre candidats, entreprises et prestataires. Les numéros WhatsApp
            partagés s&apos;ouvrent en un clic.
          </p>
        </div>
        <Link href="/opportunites" className="btn btn-secondary btn-sm">
          Voir les offres
        </Link>
      </div>

      <MessagingWorkspace target={target} onTargetHandled={handleTarget} />
    </div>
  );
}

export default function MessagesPage() {
  return (
    <Suspense
      fallback={
        <div className="container" style={{ paddingTop: "2rem" }}>
          <div className="card">Chargement de la messagerie…</div>
        </div>
      }
    >
      <MessagesContent />
    </Suspense>
  );
}
