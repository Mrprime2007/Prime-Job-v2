"use client";

import { CheckCircle2, MapPin, MessageSquare } from "lucide-react";
import { formatXAF } from "@/lib/api";
import { ServiceOffering } from "@/types";

interface ServiceCardProps {
  service: ServiceOffering;
  onContact?: (service: ServiceOffering) => void;
}

export function ServiceCard({ service, onContact }: ServiceCardProps) {
  return (
    <article className="card card-hover" style={{ display: "flex", flexDirection: "column", gap: "0.8rem" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "0.5rem" }}>
        <span className="badge badge-blue">{service.domain}</span>
        {service.remote_available && <span className="badge badge-green">À distance possible</span>}
      </div>

      <div>
        <h3 style={{ fontSize: "1.06rem", fontWeight: 700 }}>{service.title}</h3>
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "0.4rem",
            marginTop: "0.3rem",
            fontSize: "0.86rem",
            color: "var(--text-muted)",
          }}
        >
          <span>{service.provider.business_name || service.provider.user.full_name}</span>
          {service.provider.is_verified && <CheckCircle2 size={14} color="var(--accent)" />}
        </div>
      </div>

      <p style={{ fontSize: "0.9rem", color: "var(--text-muted)" }}>{service.description}</p>

      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem" }}>
        {service.skills.slice(0, 4).map((s) => (
          <span key={s.id} className="badge badge-gray" style={{ fontSize: "0.75rem" }}>
            {s.name}
          </span>
        ))}
      </div>

      <div
        style={{
          marginTop: "auto",
          paddingTop: "0.75rem",
          borderTop: "1px solid var(--border)",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
        }}
      >
        <div>
          <div style={{ fontWeight: 700, fontSize: "0.95rem", color: "var(--primary-dark)" }}>
            {service.pricing_type === "sur_devis"
              ? "Sur devis"
              : `${formatXAF(service.price_xaf)}${service.pricing_type === "horaire" ? " /h" : ""}`}
          </div>
          <div style={{ fontSize: "0.8rem", color: "var(--text-muted)", display: "flex", alignItems: "center", gap: "0.25rem" }}>
            <MapPin size={12} /> {service.city}
          </div>
        </div>
        {onContact && (
          <button type="button" onClick={() => onContact(service)} className="btn btn-primary btn-sm">
            <MessageSquare size={14} />
            <span>Contacter</span>
          </button>
        )}
      </div>
    </article>
  );
}
