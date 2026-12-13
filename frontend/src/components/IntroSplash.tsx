"use client";

import { useEffect, useRef, useState } from "react";

/**
 * Écran d'ouverture : logo + « Bienvenue sur Prime Job ».
 * Affiché à chaque ouverture de l'application, ignorable d'un clic ou d'une touche.
 */
export function IntroSplash() {
  const [visible, setVisible] = useState(true);
  const [leaving, setLeaving] = useState(false);
  const timers = useRef<number[]>([]);
  const dismissed = useRef(false);

  useEffect(() => {
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const hold = reduceMotion ? 600 : 1900;
    const exit = reduceMotion ? 180 : 500;

    const clearTimers = () => {
      timers.current.forEach((id) => window.clearTimeout(id));
      timers.current = [];
    };

    const unlockScroll = () => {
      document.body.style.overflow = "";
    };

    const finish = () => {
      setVisible(false);
      unlockScroll();
    };

    const dismiss = () => {
      if (dismissed.current) return;
      dismissed.current = true;
      clearTimers();
      setLeaving(true);
      timers.current.push(window.setTimeout(finish, reduceMotion ? 120 : 480));
    };

    document.body.style.overflow = "hidden";
    timers.current.push(window.setTimeout(() => setLeaving(true), hold));
    timers.current.push(window.setTimeout(finish, hold + exit));

    window.addEventListener("keydown", dismiss, { once: true });
    window.addEventListener("pointerdown", dismiss, { once: true });

    return () => {
      clearTimers();
      unlockScroll();
      window.removeEventListener("keydown", dismiss);
      window.removeEventListener("pointerdown", dismiss);
    };
  }, []);

  if (!visible) return null;

  return (
    <div
      className={`intro-splash${leaving ? " is-leaving" : ""}`}
      role="status"
      aria-live="polite"
      aria-label="Bienvenue sur Prime Job"
    >
      <div className="intro-splash-content">
        <div className="intro-logo-halo">
          <img src="/logo.png" alt="" className="intro-logo" aria-hidden="true" />
        </div>
        <p className="intro-welcome">
          <span>Bienvenue sur</span> <strong>Prime Job</strong>
        </p>
        <p className="intro-tagline">Emploi · Stages · Services professionnels</p>
        <div className="intro-progress" aria-hidden="true">
          <span />
        </div>
      </div>
    </div>
  );
}
