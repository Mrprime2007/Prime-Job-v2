"use client";

import { Moon, Sun, Monitor } from "lucide-react";
import { useEffect, useState } from "react";

type ThemeMode = "system" | "light" | "dark";

export function ThemeToggle() {
  const [mode, setMode] = useState<ThemeMode>("system");

  useEffect(() => {
    const saved = (localStorage.getItem("primejob_theme") as ThemeMode) || "system";
    setMode(saved);
    applyTheme(saved);
  }, []);

  const applyTheme = (next: ThemeMode) => {
    const root = document.documentElement;
    if (next === "system") {
      root.removeAttribute("data-theme");
    } else {
      root.setAttribute("data-theme", next);
    }
  };

  const cycleTheme = () => {
    const order: ThemeMode[] = ["system", "light", "dark"];
    const next = order[(order.indexOf(mode) + 1) % order.length];
    setMode(next);
    localStorage.setItem("primejob_theme", next);
    applyTheme(next);
  };

  return (
    <button
      type="button"
      onClick={cycleTheme}
      className="btn btn-secondary btn-sm"
      title={`Thème actuel : ${mode === "system" ? "Automatique (appareil)" : mode === "dark" ? "Sombre" : "Clair"}`}
    >
      {mode === "dark" ? <Moon size={15} /> : mode === "light" ? <Sun size={15} /> : <Monitor size={15} />}
      <span className="hide-mobile" style={{ fontSize: "0.78rem" }}>
        {mode === "system" ? "Auto" : mode === "dark" ? "Sombre" : "Clair"}
      </span>
    </button>
  );
}
