"use client";

import { RotateCcw, Sparkles, TriangleAlert } from "lucide-react";
import { PrimeSearchResponse } from "@/types";

interface PrimeSearchSummaryProps {
  result: PrimeSearchResponse;
  onReset: () => void;
}

export function PrimeSearchSummary({ result, onReset }: PrimeSearchSummaryProps) {
  const chips = result.criteria_display || [];

  return (
    <div className="primesearch-summary" aria-live="polite">
      <div className="primesearch-summary-head">
        <div className="primesearch-summary-title">
          <Sparkles size={15} aria-hidden="true" />
          <strong>Recherche PrimeSearch</strong>
          <span className="primesearch-summary-query">« {result.query} »</span>
        </div>
        <button type="button" className="btn btn-secondary btn-sm" onClick={onReset}>
          <RotateCcw size={13} /> Effacer la recherche
        </button>
      </div>

      {chips.length > 0 ? (
        <div className="primesearch-chips">
          {chips.map((chip) => (
            <span key={chip.key} className="badge badge-green">
              {chip.label} :{" "}
              {chip.values && chip.values.length > 0
                ? chip.values.join(", ")
                : chip.value}
            </span>
          ))}
        </div>
      ) : (
        <p className="primesearch-summary-empty">
          Aucun critère précis détecté : voici les opportunités les plus récentes.
        </p>
      )}

      {result.relaxed && result.notice && (
        <p className="primesearch-notice">
          <TriangleAlert size={14} aria-hidden="true" />
          <span>
            {result.notice}
            {result.removed_criteria.length > 0 && (
              <> Critères retirés : {result.removed_criteria.join(", ").toLowerCase()}.</>
            )}
          </span>
        </p>
      )}

      {result.ai_guidance && (
        <div
          className="primesearch-summary-guide"
          style={{
            display: "flex",
            alignItems: "flex-start",
            gap: "0.45rem",
            marginTop: "0.7rem",
            padding: "0.6rem 0.75rem",
            borderRadius: "10px",
            background: "var(--surface-muted)",
            fontSize: "0.84rem",
          }}
        >
          <Sparkles size={14} aria-hidden="true" style={{ flexShrink: 0, marginTop: "0.1rem" }} />
          <span>
            {result.ai_guidance.summary && <strong>{result.ai_guidance.summary}</strong>}
            {result.ai_guidance.tip && (
              <>
                {result.ai_guidance.summary ? " " : ""}
                <em>{result.ai_guidance.tip}</em>
              </>
            )}
          </span>
        </div>
      )}

      <p className="primesearch-summary-count">
        {result.relaxed
          ? `${result.count} résultat(s) proposé(s) après élargissement`
          : `${result.total_found} opportunité(s) correspondante(s) — ${result.count} affichée(s)`}
      </p>
    </div>
  );
}
