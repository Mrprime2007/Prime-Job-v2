"use client";

import Link from "next/link";
import { Bookmark, Building2, CheckCircle2, Clock, MapPin, Sparkles } from "lucide-react";
import { formatXAF } from "@/lib/api";
import { Opportunity } from "@/types";

interface OpportunityCardProps {
  opportunity: Opportunity;
  onToggleSave?: (slug: string) => void;
}

export function OpportunityCard({ opportunity, onToggleSave }: OpportunityCardProps) {
  const isStage = opportunity.opportunity_type === "STAGE";

  return (
    <article className="card card-hover" style={{ display: "flex", flexDirection: "column", gap: "0.85rem" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: "0.5rem" }}>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem" }}>
          <span className={`badge ${isStage ? "badge-green" : "badge-blue"}`}>
            {isStage ? `Stage ${opportunity.internship_type || ""}` : opportunity.contract_type || "Emploi"}
          </span>
          <span className="badge badge-gray">{opportunity.work_mode}</span>
          {opportunity.match_score !== null && (
            <span className="badge badge-amber">
              <Sparkles size={12} />
              PrimeMatch {opportunity.match_score}%
            </span>
          )}
        </div>
        {onToggleSave && (
          <button
            type="button"
            onClick={() => onToggleSave(opportunity.slug)}
            className="btn btn-secondary btn-sm"
            title={opportunity.is_saved ? "Retirer des favoris" : "Sauvegarder"}
            style={{ padding: "0.35rem 0.55rem" }}
          >
            <Bookmark
              size={15}
              fill={opportunity.is_saved ? "var(--primary)" : "none"}
              color={opportunity.is_saved ? "var(--primary)" : "currentColor"}
            />
          </button>
        )}
      </div>

      <div>
        <Link href={`/opportunites/${opportunity.slug}`}>
          <h3 style={{ fontSize: "1.08rem", fontWeight: 700, color: "var(--text)" }}>
            {opportunity.title}
          </h3>
        </Link>
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "0.45rem",
            marginTop: "0.3rem",
            fontSize: "0.88rem",
            color: "var(--text-muted)",
          }}
        >
          <Building2 size={14} />
          <span>{opportunity.company?.name}</span>
          {opportunity.company?.is_verified && (
            <span title="Entreprise vérifiée" style={{ display: "inline-flex" }}>
              <CheckCircle2 size={14} color="var(--accent)" />
            </span>
          )}
        </div>
      </div>

      <p
        style={{
          fontSize: "0.9rem",
          color: "var(--text-muted)",
          display: "-webkit-box",
          WebkitLineClamp: 2,
          WebkitBoxOrient: "vertical",
          overflow: "hidden",
        }}
      >
        {opportunity.description}
      </p>

      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem" }}>
        {opportunity.required_skills.slice(0, 4).map((s) => (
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
          fontSize: "0.84rem",
          color: "var(--text-muted)",
        }}
      >
        <div style={{ display: "flex", gap: "0.9rem", alignItems: "center" }}>
          <span style={{ display: "inline-flex", alignItems: "center", gap: "0.25rem" }}>
            <MapPin size={14} /> {opportunity.location_city}
          </span>
          {isStage && opportunity.duration_months ? (
            <span style={{ display: "inline-flex", alignItems: "center", gap: "0.25rem" }}>
              <Clock size={14} /> {opportunity.duration_months} mois
            </span>
          ) : (
            <span>
              {opportunity.salary_min ? formatXAF(opportunity.salary_min) : "Salaire compétitif"}
            </span>
          )}
        </div>
        <Link href={`/opportunites/${opportunity.slug}`} className="btn btn-primary btn-sm">
          Voir l&apos;offre
        </Link>
      </div>
    </article>
  );
}
