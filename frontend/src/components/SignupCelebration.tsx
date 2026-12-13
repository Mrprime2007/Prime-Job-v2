"use client";

import { CSSProperties, useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { UserRole } from "@/types";

const COPY: Record<UserRole, { kicker: string; title: (name: string) => string; subtitle: string }> = {
  CANDIDAT: {
    kicker: "Compte candidat créé",
    title: (name) => `Bonne route, ${name} !`,
    subtitle: "Ton profil est en ligne. Les opportunités n'attendent plus que toi.",
  },
  RECRUTEUR: {
    kicker: "Compte recruteur créé",
    title: (name) => `Bienvenue dans l'équipe, ${name} !`,
    subtitle: "Ta page entreprise est ouverte : publie ta première offre et trouve ton talent.",
  },
  PRESTATAIRE: {
    kicker: "Compte prestataire créé",
    title: (name) => `Ta vitrine est ouverte, ${name} !`,
    subtitle: "Ajoute tes services, soigne ton profil et laisse les clients venir.",
  },
  ADMIN: {
    kicker: "Compte créé",
    title: (name) => `Bienvenue, ${name} !`,
    subtitle: "Ton espace est prêt.",
  },
};

const CONFETTI_COLORS = ["#4f46e5", "#2563eb", "#06b6d4", "#10b981", "#f59e0b", "#f472b6"];

type Confetti = {
  id: number;
  style: CSSProperties;
  round: boolean;
};

function buildConfetti(): Confetti[] {
  return Array.from({ length: 22 }, (_, index) => {
    const angle = (index / 22) * Math.PI * 2 + (index % 3) * 0.22;
    const distance = 120 + ((index * 37) % 110);
    const tx = Math.cos(angle) * distance;
    const ty = Math.sin(angle) * distance - 40;
    return {
      id: index,
      round: index % 4 === 0,
      style: {
        "--tx": `${Math.round(tx)}px`,
        "--ty": `${Math.round(ty)}px`,
        "--rot": `${(index * 47) % 360}deg`,
        "--delay": `${0.12 + (index % 7) * 0.045}s`,
        "--color": CONFETTI_COLORS[index % CONFETTI_COLORS.length],
      } as CSSProperties,
    };
  });
}

/**
 * Célébration après inscription : le logo tourne en s'ouvrant, une pluie de
 * confettis aux couleurs de la marque, puis un message personnalisé.
 * L'écran se ferme seul, au clic ou avec Échap.
 */
export function SignupCelebration({
  firstName,
  role,
  onDone,
}: {
  firstName: string;
  role: UserRole;
  onDone: () => void;
}) {
  const [leaving, setLeaving] = useState(false);
  const [mounted, setMounted] = useState(false);
  const finished = useRef(false);
  const exitTimer = useRef<number | null>(null);
  const actionRef = useRef<HTMLButtonElement | null>(null);
  const onDoneRef = useRef(onDone);
  onDoneRef.current = onDone;
  const confetti = useMemo(buildConfetti, []);
  const copy = COPY[role] || COPY.CANDIDAT;
  const name = firstName.trim() || "champion";

  useEffect(() => {
    setMounted(true);
  }, []);

  useEffect(() => {
    if (mounted) actionRef.current?.focus({ preventScroll: true });
  }, [mounted]);

  useEffect(() => {
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const hold = reduceMotion ? 2600 : 5200;
    document.body.style.overflow = "hidden";

    const finish = () => {
      if (finished.current) return;
      finished.current = true;
      setLeaving(true);
      exitTimer.current = window.setTimeout(() => onDoneRef.current(), reduceMotion ? 120 : 460);
    };

    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") finish();
    };

    const auto = window.setTimeout(finish, hold);
    window.addEventListener("keydown", onKey);

    return () => {
      window.clearTimeout(auto);
      if (exitTimer.current) window.clearTimeout(exitTimer.current);
      window.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, []);

  if (!mounted) return null;

  return createPortal(
    <div
      className={`signup-celebration${leaving ? " is-leaving" : ""}`}
      role="dialog"
      aria-modal="true"
      aria-labelledby="signup-celebration-title"
    >
      <div className="signup-celebration-rays" aria-hidden="true" />
      <div className="signup-confetti" aria-hidden="true">
        {confetti.map((piece) => (
          <span
            key={piece.id}
            className={`signup-confetti-piece${piece.round ? " is-round" : ""}`}
            style={piece.style}
          />
        ))}
      </div>

      <div className="signup-celebration-card">
        <div className="signup-logo-stage">
          <span className="signup-logo-orbit" aria-hidden="true" />
          <img src="/logo.png" alt="" className="signup-logo" aria-hidden="true" />
        </div>

        <p className="signup-kicker">{copy.kicker}</p>
        <h2 id="signup-celebration-title" className="signup-title">
          {copy.title(name)}
        </h2>
        <p className="signup-subtitle">{copy.subtitle}</p>

        <button
          type="button"
          className="btn btn-primary signup-enter"
          ref={actionRef}
          onClick={() => {
            if (finished.current) return;
            finished.current = true;
            setLeaving(true);
            exitTimer.current = window.setTimeout(() => onDoneRef.current(), 260);
          }}
        >
          Entrer dans mon espace
          <span aria-hidden="true">→</span>
        </button>

        <p className="signup-closing">Belle expérience sur Prime Job.</p>
      </div>
    </div>,
    document.body,
  );
}
