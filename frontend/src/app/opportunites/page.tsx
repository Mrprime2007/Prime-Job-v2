"use client";

import { useCallback, useEffect, useState } from "react";
import { Filter, Navigation } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { detectUserLocation } from "@/lib/geo";
import { Opportunity, PaginatedResponse, PrimeSearchResponse } from "@/types";
import { OpportunityCard } from "@/components/OpportunityCard";
import { PrimeSearchBar } from "@/components/PrimeSearchBar";
import { PrimeSearchSummary } from "@/components/PrimeSearchSummary";

export default function OpportunitiesPage() {
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchResult, setSearchResult] = useState<PrimeSearchResponse | null>(null);
  const [searchError, setSearchError] = useState<string | null>(null);
  const [searching, setSearching] = useState(false);
  const [searchResetKey, setSearchResetKey] = useState(0);
  const [geoStatus, setGeoStatus] = useState<string | null>(null);

  const [filters, setFilters] = useState({
    q: "",
    opportunity_type: "",
    location: "",
    experience_level: "",
    work_mode: "",
    contract_type: "",
  });

  const loadOpportunities = useCallback(async () => {
    setLoading(true);
    setSearchResult(null);
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => {
      if (v) params.set(k, v);
    });
    try {
      const res = await apiFetch<PaginatedResponse<Opportunity>>(
        `/opportunities/?${params.toString()}`
      );
      setOpportunities(res.results);
    } catch {
      setOpportunities([]);
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    loadOpportunities();
  }, [loadOpportunities]);

  const handlePrimeSearch = async (query: string) => {
    setSearching(true);
    setSearchError(null);
    try {
      const res = await apiFetch<PrimeSearchResponse>("/ai/primesearch/", {
        method: "POST",
        body: JSON.stringify({ query }),
      });
      setSearchResult(res);
      setOpportunities(res.results);
    } catch (err) {
      setSearchError(
        err instanceof Error ? err.message : "PrimeSearch est momentanément indisponible."
      );
    } finally {
      setSearching(false);
    }
  };

  const resetSearch = () => {
    setSearchError(null);
    setSearchResetKey((key) => key + 1);
    loadOpportunities();
  };

  const handleToggleSave = async (slug: string) => {
    try {
      const res = await apiFetch<{ saved: boolean }>(`/opportunities/${slug}/toggle_save/`, {
        method: "POST",
      });
      setOpportunities((prev) =>
        prev.map((o) => (o.slug === slug ? { ...o, is_saved: res.saved } : o))
      );
    } catch {
      // requires candidate auth
    }
  };

  return (
    <div className="container" style={{ paddingTop: "2rem" }}>
      <h1 style={{ fontSize: "1.8rem", fontWeight: 800 }}>Explorer les emplois et stages</h1>
      <p style={{ color: "var(--text-muted)", marginBottom: "1.25rem" }}>
        Utilisez la recherche multicritère ou décrivez votre besoin en langage naturel avec PrimeSearch.
      </p>

      <div style={{ marginBottom: "1.5rem" }}>
        <PrimeSearchBar
          key={searchResetKey}
          loading={searching}
          onSearch={handlePrimeSearch}
          onReset={resetSearch}
        />
      </div>

      {searchError && (
        <div className="primesearch-error" role="alert">
          {searchError}
        </div>
      )}

      {searchResult && (
        <div style={{ marginBottom: "1.25rem" }}>
          <PrimeSearchSummary result={searchResult} onReset={resetSearch} />
        </div>
      )}

      <div className="card" style={{ marginBottom: "1.5rem" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "0.75rem", marginBottom: "0.9rem" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", fontWeight: 700 }}>
            <Filter size={16} /> Filtres multicritères
          </div>
          <button
            type="button"
            className="btn btn-accent btn-sm"
            onClick={async () => {
              setGeoStatus("Détection GPS en cours...");
              try {
                const geo = await detectUserLocation();
                setFilters((prev) => ({ ...prev, location: geo.city }));
                setGeoStatus(`Position détectée : ${geo.city}, ${geo.country} (${geo.source})`);
              } catch (err) {
                setGeoStatus(err instanceof Error ? err.message : "Géolocalisation indisponible.");
              }
            }}
          >
            <Navigation size={14} /> Autour de moi (GPS)
          </button>
        </div>
        {geoStatus && (
          <div style={{ fontSize: "0.84rem", color: "var(--accent)", marginBottom: "0.75rem", fontWeight: 600 }}>
            {geoStatus}
          </div>
        )}
        {searchResult && (
          <p className="primesearch-filter-hint">
            Modifier un filtre quitte les résultats PrimeSearch et relance la recherche manuelle.
          </p>
        )}
        <div className="grid grid-3">
          <input
            className="input"
            placeholder="Mots-clés, compétence, entreprise..."
            value={filters.q}
            onChange={(e) => setFilters({ ...filters, q: e.target.value })}
          />
          <select
            className="select"
            value={filters.opportunity_type}
            onChange={(e) => setFilters({ ...filters, opportunity_type: e.target.value })}
          >
            <option value="">Tous types (Emploi & Stage)</option>
            <option value="EMPLOI">Offre d&apos;emploi</option>
            <option value="STAGE">Stage</option>
          </select>
          <input
            className="input"
            placeholder="Ville (ex: Yaoundé, Douala)"
            value={filters.location}
            onChange={(e) => setFilters({ ...filters, location: e.target.value })}
          />
          <select
            className="select"
            value={filters.experience_level}
            onChange={(e) => setFilters({ ...filters, experience_level: e.target.value })}
          >
            <option value="">Tout niveau d&apos;expérience</option>
            <option value="sans_experience">Sans expérience / Étudiant</option>
            <option value="junior">Junior (1-2 ans)</option>
            <option value="intermediaire">Intermédiaire (3-5 ans)</option>
            <option value="senior">Senior (5+ ans)</option>
          </select>
          <select
            className="select"
            value={filters.work_mode}
            onChange={(e) => setFilters({ ...filters, work_mode: e.target.value })}
          >
            <option value="">Tout mode de travail</option>
            <option value="presentiel">Présentiel</option>
            <option value="hybride">Hybride</option>
            <option value="teletravail">Télétravail</option>
          </select>
          <select
            className="select"
            value={filters.contract_type}
            onChange={(e) => setFilters({ ...filters, contract_type: e.target.value })}
          >
            <option value="">Tout contrat</option>
            <option value="CDI">CDI</option>
            <option value="CDD">CDD</option>
            <option value="FREELANCE">Freelance</option>
            <option value="TEMPS_PARTIEL">Temps partiel</option>
          </select>
        </div>
      </div>

      {loading ? (
        <div className="card">Chargement des opportunités...</div>
      ) : opportunities.length === 0 ? (
        <div className="card" style={{ textAlign: "center", color: "var(--text-muted)" }}>
          {searchResult
            ? "Aucun résultat pour cette recherche. Reformulez votre besoin ou utilisez les filtres multicritères."
            : "Aucune opportunité ne correspond à ces critères."}
        </div>
      ) : (
        <div className="grid grid-3">
          {opportunities.map((opp) => (
            <OpportunityCard key={opp.id} opportunity={opp} onToggleSave={handleToggleSave} />
          ))}
        </div>
      )}
      {searchResult && opportunities.length > 0 && (
        <p className="primesearch-footer">
          {searchResult.total_found} résultat(s) trouvé(s) — {opportunities.length} affiché(s).
        </p>
      )}
    </div>
  );
}
