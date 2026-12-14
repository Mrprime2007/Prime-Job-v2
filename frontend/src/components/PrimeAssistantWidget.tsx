"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

export function PrimeAssistantWidget() {
  const pathname = usePathname();

  if (pathname === "/assistant") return null;

  return (
    <Link
      href="/assistant"
      className="assistant-fab"
      aria-label="Ouvrir l'espace conversation de PrimeAssistant IA"
    >
      <img src="/logo.png" alt="" className="assistant-fab-logo" />
      <span>PrimeAssistant IA</span>
    </Link>
  );
}
