"use client";

import { CSSProperties, useEffect, useRef, useState } from "react";
import { CloudRain, Droplets, Flower2, Leaf, Power, Snowflake, Sparkles } from "lucide-react";

type Season = "auto" | "hiver" | "automne" | "printemps" | "pluie" | "rosee" | "off";
type ActiveSeason = Exclude<Season, "auto" | "off"> | "off";

const STORAGE_KEY = "primejob_ambient";

const MODES: Season[] = ["auto", "hiver", "automne", "printemps", "pluie", "rosee", "off"];

const LABELS: Record<Season, string> = {
  auto: "Automatique selon la saison",
  hiver: "Hiver — neige",
  automne: "Automne — feuilles",
  printemps: "Printemps — pétales",
  pluie: "Pluie",
  rosee: "Rosée du matin",
  off: "Ambiance désactivée",
};

const ICONS = {
  auto: Sparkles,
  hiver: Snowflake,
  automne: Leaf,
  printemps: Flower2,
  pluie: CloudRain,
  rosee: Droplets,
  off: Power,
} as const;

const COUNTS: Record<Exclude<ActiveSeason, "off">, number> = {
  hiver: 56,
  automne: 28,
  printemps: 34,
  pluie: 68,
  rosee: 22,
};

interface Particle {
  id: string;
  left: number;
  top: number;
  size: number;
  delay: number;
  duration: number;
  drift: number;
  opacity: number;
  blur: number;
}

function resolveAutoSeason(): ActiveSeason {
  const month = new Date().getMonth(); // 0 = janvier
  if (month === 11 || month <= 1) return "hiver";
  if (month <= 4) return "printemps";
  if (month <= 7) return "pluie";
  return "automne";
}

function createParticles(season: Exclude<ActiveSeason, "off">, count: number): Particle[] {
  return Array.from({ length: count }, (_, index) => {
    const duration =
      season === "pluie"
        ? 0.9 + Math.random() * 0.7
        : season === "hiver"
          ? 9 + Math.random() * 8
          : season === "automne"
            ? 10 + Math.random() * 9
            : season === "printemps"
              ? 9 + Math.random() * 7
              : 8 + Math.random() * 7;

    const size =
      season === "pluie"
        ? 10 + Math.random() * 12
        : season === "hiver"
          ? 3 + Math.random() * 4
          : season === "automne"
            ? 8 + Math.random() * 8
            : season === "printemps"
              ? 5 + Math.random() * 5
              : 6 + Math.random() * 10;

    const drift = (Math.random() * 2 - 1) * (season === "pluie" ? 8 : season === "rosee" ? 18 : 48);

    return {
      id: `${season}-${index}`,
      left: Math.random() * 100,
      top: season === "rosee" ? 8 + Math.random() * 84 : -12 - Math.random() * 8,
      size,
      // Un délai négatif répartit immédiatement les particules dans leur chute.
      delay: -Math.random() * duration,
      duration,
      drift,
      opacity: season === "pluie" ? 0.3 + Math.random() * 0.35 : 0.45 + Math.random() * 0.4,
      blur: season === "rosee" ? Math.random() * 2 : season === "hiver" ? Math.random() * 0.6 : 0,
    };
  });
}

export function AmbientLayer() {
  const [mode, setMode] = useState<Season>("auto");
  const [resolved, setResolved] = useState<ActiveSeason>("hiver");
  const [particles, setParticles] = useState<Particle[]>([]);
  const [mounted, setMounted] = useState(false);
  const [reducedMotion, setReducedMotion] = useState(false);
  const [label, setLabel] = useState<string | null>(null);
  const labelTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    const saved = localStorage.getItem(STORAGE_KEY) as Season | null;
    if (saved && MODES.includes(saved)) {
      setMode(saved);
    }
    setMounted(true);

    const query = window.matchMedia("(prefers-reduced-motion: reduce)");
    const update = () => setReducedMotion(query.matches);
    update();

    if (typeof query.addEventListener === "function") {
      query.addEventListener("change", update);
      return () => query.removeEventListener("change", update);
    }
    // Anciens navigateurs
    query.addListener(update);
    return () => query.removeListener(update);
  }, []);

  useEffect(() => {
    if (!mounted) return;

    const active: ActiveSeason = mode === "auto" ? resolveAutoSeason() : mode;
    setResolved(active);

    if (active === "off" || reducedMotion) {
      setParticles([]);
      return;
    }

    const mobile = window.matchMedia("(max-width: 768px)").matches;
    const count = Math.max(8, Math.round(COUNTS[active] * (mobile ? 0.55 : 1)));
    setParticles(createParticles(active, count));
  }, [mode, mounted, reducedMotion]);

  useEffect(() => {
    return () => {
      if (labelTimer.current) clearTimeout(labelTimer.current);
    };
  }, []);

  const cycleMode = () => {
    const next = MODES[(MODES.indexOf(mode) + 1) % MODES.length];
    setMode(next);
    localStorage.setItem(STORAGE_KEY, next);

    setLabel(next === "auto" ? `Automatique · ${LABELS[resolved]}` : LABELS[next]);
    if (labelTimer.current) clearTimeout(labelTimer.current);
    labelTimer.current = setTimeout(() => setLabel(null), 1800);
  };

  // Aucun rendu côté serveur ni si l'utilisateur réduit les animations :
  // évite tout décalage d'hydratation et respecte l'accessibilité.
  if (!mounted || reducedMotion) return null;

  const Icon = ICONS[mode];

  return (
    <>
      {resolved !== "off" && (
        <div className={`ambient-layer ambient-${resolved}`} aria-hidden="true">
          {particles.map((particle) => (
            <span
              key={particle.id}
              className="ambient-particle"
              style={
                {
                  "--left": `${particle.left}%`,
                  "--top": `${particle.top}%`,
                  "--size": `${particle.size}px`,
                  "--delay": `${particle.delay}s`,
                  "--duration": `${particle.duration}s`,
                  "--drift": `${particle.drift}px`,
                  "--opacity": particle.opacity.toFixed(2),
                  "--blur": `${particle.blur}px`,
                } as CSSProperties
              }
            />
          ))}
        </div>
      )}

      <div className="ambient-control-wrap">
        {label && (
          <span className="ambient-label" role="status">
            {label}
          </span>
        )}
        <button
          type="button"
          className="ambient-control"
          onClick={cycleMode}
          title={`Ambiance : ${LABELS[mode]}`}
          aria-label={`Changer l'ambiance (actuelle : ${LABELS[mode]})`}
        >
          <Icon size={17} aria-hidden="true" />
        </button>
      </div>
    </>
  );
}
