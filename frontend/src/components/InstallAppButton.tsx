"use client";

import { Download, Smartphone } from "lucide-react";
import { useEffect, useState } from "react";

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

export function InstallAppButton({ compact = false }: { compact?: boolean }) {
  const [deferredPrompt, setDeferredPrompt] = useState<BeforeInstallPromptEvent | null>(null);
  const [installed, setInstalled] = useState(false);
  const [showGuide, setShowGuide] = useState(false);

  useEffect(() => {
    if (typeof window === "undefined") return;

    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => {});
    }

    if (window.matchMedia("(display-mode: standalone)").matches) {
      setInstalled(true);
    }

    const onBeforeInstall = (e: Event) => {
      e.preventDefault();
      setDeferredPrompt(e as BeforeInstallPromptEvent);
    };
    const onInstalled = () => {
      setInstalled(true);
      setDeferredPrompt(null);
    };

    window.addEventListener("beforeinstallprompt", onBeforeInstall);
    window.addEventListener("appinstalled", onInstalled);
    return () => {
      window.removeEventListener("beforeinstallprompt", onBeforeInstall);
      window.removeEventListener("appinstalled", onInstalled);
    };
  }, []);

  if (installed) return null;

  const handleInstall = async () => {
    if (deferredPrompt) {
      await deferredPrompt.prompt();
      const choice = await deferredPrompt.userChoice;
      if (choice.outcome === "accepted") {
        setInstalled(true);
      }
      setDeferredPrompt(null);
    } else {
      setShowGuide(true);
    }
  };

  return (
    <>
      <button
        type="button"
        onClick={handleInstall}
        className={compact ? "btn btn-secondary btn-sm" : "btn btn-accent"}
        title="Installer Prime Job V2 sur PC ou téléphone"
      >
        {compact ? <Download size={15} /> : <Smartphone size={16} />}
        <span>{compact ? "Installer" : "Télécharger l'app (PC & Mobile)"}</span>
      </button>

      {showGuide && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(9, 13, 22, 0.65)",
            backdropFilter: "blur(6px)",
            display: "grid",
            placeItems: "center",
            padding: "1rem",
            zIndex: 80,
          }}
        >
          <div className="card" style={{ maxWidth: "460px", width: "100%" }}>
            <h3 style={{ fontSize: "1.15rem", fontWeight: 800, marginBottom: "0.5rem" }}>
              Installer Prime Job V2 sur votre appareil
            </h3>
            <p style={{ fontSize: "0.9rem", color: "var(--text-muted)", marginBottom: "0.85rem" }}>
              Prime Job V2 est une application web progressive (PWA) installable sans store :
            </p>
            <ul style={{ paddingLeft: "1.2rem", fontSize: "0.88rem", color: "var(--text-muted)", display: "flex", flexDirection: "column", gap: "0.45rem" }}>
              <li><strong>PC (Chrome / Edge) :</strong> cliquez sur l&apos;icône d&apos;installation dans la barre d&apos;adresse (en haut à droite).</li>
              <li><strong>Android (Chrome) :</strong> menu ⋮ puis <em>« Installer l&apos;application »</em>.</li>
              <li><strong>iPhone / iPad (Safari) :</strong> bouton <em>Partager</em> puis <em>« Sur l&apos;écran d&apos;accueil »</em>.</li>
            </ul>
            <div style={{ display: "flex", justifyContent: "flex-end", marginTop: "1rem" }}>
              <button type="button" className="btn btn-primary btn-sm" onClick={() => setShowGuide(false)}>
                Compris
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
