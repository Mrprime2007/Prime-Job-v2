"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Briefcase, Cpu, GraduationCap, Wrench } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { Opportunity, PaginatedResponse, PrimeSearchResponse, ServiceOffering } from "@/types";
import { PrimeSearchBar } from "@/components/PrimeSearchBar";
import { PrimeSearchSummary } from "@/components/PrimeSearchSummary";
import { OpportunityCard } from "@/components/OpportunityCard";
import { ServiceCard } from "@/components/ServiceCard";
import { InstallAppButton } from "@/components/InstallAppButton";

export default function HomePage() {
  const [opportunities, setOpportunities] = useState<Opportunity[]>([]);
  const [services, setServices] = useState<ServiceOffering[]>([]);
  const [searchResult, setSearchResult] = useState<PrimeSearchResponse | null>(null);
  const [searchError, setSearchError] = useState<string | null>(null);
  const [searchLoading, setSearchLoading] = useState(false);
  const [searchResetKey, setSearchResetKey] = useState(0);

  const loadRecentOpportunities = () => {
    apiFetch<PaginatedResponse<Opportunity>>("/opportunities/")
      .then((res) => setOpportunities(res.results.slice(0, 6)))
      .catch(() => {});
  };

  useEffect(() => {
    loadRecentOpportunities();
    apiFetch<PaginatedResponse<ServiceOffering>>("/services/")
      .then((res) => setServices(res.results.slice(0, 3)))
      .catch(() => {});
  }, []);

  const handlePrimeSearch = async (query: string) => {
    setSearchLoading(true);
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
      setSearchLoading(false);
    }
  };

  const resetSearch = () => {
    setSearchResult(null);
    setSearchError(null);
    setSearchResetKey((key) => key + 1);
    loadRecentOpportunities();
  };

  return (
    <div>
      {/* Hero Section */}
      <section className="hero">
        <div className="container">
          <span className="badge badge-blue" style={{ marginBottom: "0.9rem" }}>
            Plateforme intelligente • Emploi, Stages & Services Pro
          </span>
          <h1 className="hero-title">
            Trouvez votre prochaine opportunité ou le bon prestataire, propulsé par l&apos;IA.
          </h1>
          <p className="hero-subtitle">
            Prime Job réunit chercheurs d&apos;emploi, étudiants, entreprises et prestataires de
            services au Cameroun et en Afrique autour d&apos;outils intelligents : PrimeMatch,
            PrimeCV, PrimeCareer, PrimeInterview et PrimeSearch.
          </p>

          <div style={{ marginTop: "1.8rem", maxWidth: "880px" }}>
            <PrimeSearchBar
              key={searchResetKey}
              loading={searchLoading}
              onSearch={handlePrimeSearch}
              onReset={resetSearch}
            />
          </div>

          {searchError && (
            <div className="primesearch-error" role="alert">
              {searchError}
            </div>
          )}

          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.75rem", marginTop: "1.35rem" }}>
            <Link href="/opportunites" className="btn btn-primary">
              Explorer les offres & stages
            </Link>
            <Link href="/services" className="btn btn-secondary">
              Trouver un prestataire
            </Link>
            <InstallAppButton />
          </div>

          {searchResult && (
            <div style={{ marginTop: "1rem", maxWidth: "880px" }}>
              <PrimeSearchSummary result={searchResult} onReset={resetSearch} />
            </div>
          )}
        </div>
      </section>

      {/* Three Domains */}
      <section className="container" style={{ marginTop: "2.5rem" }}>
        <div className="grid grid-3">
          <Link href="/opportunites?opportunity_type=EMPLOI" className="card card-hover">
            <Briefcase size={26} color="var(--primary)" />
            <h2 style={{ marginTop: "0.75rem", fontSize: "1.1rem" }}>Offres d&apos;emploi</h2>
            <p style={{ marginTop: "0.35rem", color: "var(--text-muted)", fontSize: "0.92rem" }}>
              CDI, CDD, freelance et postes ciblés avec score de compatibilité PrimeMatch.
            </p>
          </Link>
          <Link href="/opportunites?opportunity_type=STAGE" className="card card-hover">
            <GraduationCap size={26} color="var(--accent)" />
            <h2 style={{ marginTop: "0.75rem", fontSize: "1.1rem" }}>Stages & Insertion</h2>
            <p style={{ marginTop: "0.35rem", color: "var(--text-muted)", fontSize: "0.92rem" }}>
              Stages académiques, professionnels et préprofessionnels pour étudiants et diplômés.
            </p>
          </Link>
          <Link href="/services" className="card card-hover">
            <Wrench size={26} color="var(--warning)" />
            <h2 style={{ marginTop: "0.75rem", fontSize: "1.1rem" }}>Services professionnels</h2>
            <p style={{ marginTop: "0.35rem", color: "var(--text-muted)", fontSize: "0.92rem" }}>
              Trouvez des prestataires qualifiés et suivez vos demandes de prestation.
            </p>
          </Link>
        </div>
      </section>

      {/* Opportunities List */}
      <section className="container" style={{ marginTop: "3rem" }}>
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginBottom: "1.25rem",
          }}
        >
          <div>
            <h2 style={{ fontSize: "1.45rem", fontWeight: 800 }}>
              {searchResult ? "Résultats PrimeSearch" : "Opportunités récentes"}
            </h2>
            <p style={{ color: "var(--text-muted)", fontSize: "0.92rem" }}>
              {searchResult
                ? `${opportunities.length} opportunité(s) affichée(s) sur ${searchResult.total_found} trouvée(s)`
                : `${opportunities.length} opportunité(s) affichée(s)`}
            </p>
          </div>
          <Link href="/opportunites" className="btn btn-secondary btn-sm">
            Tout explorer
          </Link>
        </div>

        {opportunities.length === 0 ? (
          <div className="card" style={{ textAlign: "center", color: "var(--text-muted)" }}>
            {searchResult
              ? "Aucune opportunité publiée ne correspond à cette recherche pour le moment. Essayez de retirer un critère ou explorez toutes les offres."
              : "Aucune opportunité publiée pour le moment. Les entreprises peuvent créer un compte recruteur et publier des offres dès maintenant."}
          </div>
        ) : (
          <div className="grid grid-3">
            {opportunities.map((opp) => (
              <OpportunityCard key={opp.id} opportunity={opp} />
            ))}
          </div>
        )}
      </section>

      {/* Services Showcase */}
      <section className="container" style={{ marginTop: "3rem" }}>
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginBottom: "1.25rem",
          }}
        >
          <div>
            <h2 style={{ fontSize: "1.45rem", fontWeight: 800 }}>Prestataires à la une</h2>
            <p style={{ color: "var(--text-muted)", fontSize: "0.92rem" }}>
              Experts disponibles pour vos projets numériques, financiers et créatifs
            </p>
          </div>
          <Link href="/services" className="btn btn-secondary btn-sm">
            Voir tous les services
          </Link>
        </div>

        <div className="grid grid-3">
          {services.map((srv) => (
            <ServiceCard key={srv.id} service={srv} />
          ))}
        </div>
      </section>

      {/* AI Suite Overview */}
      <section className="container" style={{ marginTop: "3.25rem" }}>
        <div className="card" style={{ background: "linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%)", color: "#fff" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "0.6rem", marginBottom: "0.75rem" }}>
            <Cpu size={22} color="#60a5fa" />
            <h2 style={{ fontSize: "1.35rem", fontWeight: 800 }}>Suite d&apos;Intelligence Artificielle Prime Job</h2>
          </div>
          <p style={{ color: "#cbd5e1", maxWidth: "740px", marginBottom: "1.5rem" }}>
            Chaque module assiste concrètement les candidats et recruteurs sans jamais remplacer la
            décision humaine.
          </p>
          <div className="grid grid-4">
            {[
              { name: "PrimeMatch", desc: "Compatibilité 70% compétences, 20% expérience, 10% lieu." },
              { name: "PrimeCV", desc: "Structuration, verbes d'action et adaptation à une offre." },
              { name: "PrimeCareer", desc: "Analyse des écarts de compétences et pistes d'évolution." },
              { name: "PrimeInterview", desc: "Questions ciblées et feedback structuré méthode STAR." },
            ].map((mod) => (
              <div
                key={mod.name}
                style={{
                  background: "rgba(255,255,255,0.08)",
                  borderRadius: "12px",
                  padding: "1rem",
                  border: "1px solid rgba(255,255,255,0.12)",
                }}
              >
                <div style={{ fontWeight: 700, color: "#93c5fd" }}>{mod.name}</div>
                <p style={{ fontSize: "0.86rem", color: "#e2e8f0", marginTop: "0.35rem" }}>{mod.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
