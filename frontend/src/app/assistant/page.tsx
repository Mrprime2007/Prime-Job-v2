import type { Metadata } from "next";
import { AssistantChat } from "@/components/AssistantChat";

export const metadata: Metadata = {
  title: "PrimeAssistant IA — Espace conversation | Prime Job",
  description:
    "Posez vos questions à PrimeAssistant : emploi et stages, CV, entretiens, services, LinkedIn et développement personnel.",
};

export default function AssistantPage() {
  return (
    <div className="container" style={{ paddingTop: "1.75rem", paddingBottom: "2rem" }}>
      <AssistantChat />
    </div>
  );
}
