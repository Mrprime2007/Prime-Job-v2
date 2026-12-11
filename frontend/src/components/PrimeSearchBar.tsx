"use client";

import { Search, X } from "lucide-react";
import { FormEvent, useEffect, useState } from "react";

interface PrimeSearchBarProps {
  initialQuery?: string;
  loading?: boolean;
  onSearch: (query: string) => void;
  onReset?: () => void;
}

const EXAMPLE_QUERIES = [
  "Je cherche un stage en informatique à Yaoundé, accessible à un étudiant sans expérience",
  "Développeur Python Django CDI à Douala",
  "Stage marketing digital hybride",
];

export function PrimeSearchBar({
  initialQuery = "",
  loading = false,
  onSearch,
  onReset,
}: PrimeSearchBarProps) {
  const [query, setQuery] = useState(initialQuery);

  useEffect(() => {
    setQuery(initialQuery);
  }, [initialQuery]);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    const clean = query.trim();
    if (clean && !loading) {
      onSearch(clean);
    }
  };

  const handleClear = () => {
    setQuery("");
    onReset?.();
  };

  return (
    <div>
      <form onSubmit={handleSubmit} className="primesearch-box" role="search">
        <img src="/logo.png" alt="" className="primesearch-logo" aria-hidden="true" />
        <input
          type="text"
          className="primesearch-input"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Ex : Je cherche un stage en informatique à Yaoundé sans expérience..."
          aria-label="Décrivez l'opportunité recherchée en langage naturel"
          autoComplete="off"
          maxLength={400}
        />
        {query.length > 0 && !loading && (
          <button
            type="button"
            className="primesearch-clear"
            onClick={handleClear}
            aria-label="Effacer la recherche"
            title="Effacer la recherche"
          >
            <X size={16} />
          </button>
        )}
        <button type="submit" className="btn btn-primary" disabled={loading || !query.trim()}>
          <Search size={16} />
          <span>{loading ? "Recherche..." : "PrimeSearch"}</span>
        </button>
      </form>
      <div className="primesearch-examples">
        <span>Essayer :</span>
        {EXAMPLE_QUERIES.map((ex) => (
          <button
            key={ex}
            type="button"
            disabled={loading}
            onClick={() => {
              setQuery(ex);
              onSearch(ex);
            }}
            className="badge badge-blue"
          >
            {ex}
          </button>
        ))}
      </div>
    </div>
  );
}
