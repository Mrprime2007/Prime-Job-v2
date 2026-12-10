"use client";

import { Sparkles, Search } from "lucide-react";
import { FormEvent, useState } from "react";

interface PrimeSearchBarProps {
  initialQuery?: string;
  loading?: boolean;
  onSearch: (query: string) => void;
}

const EXAMPLE_QUERIES = [
  "Je cherche un stage en informatique à Yaoundé, accessible à un étudiant sans expérience",
  "Développeur Python Django CDI à Douala",
  "Stage marketing digital hybride",
];

export function PrimeSearchBar({ initialQuery = "", loading = false, onSearch }: PrimeSearchBarProps) {
  const [query, setQuery] = useState(initialQuery);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (query.trim()) {
      onSearch(query.trim());
    }
  };

  return (
    <div>
      <form onSubmit={handleSubmit} className="primesearch-box">
        <Sparkles size={20} color="var(--primary)" style={{ marginLeft: "0.5rem", flexShrink: 0 }} />
        <input
          type="text"
          className="primesearch-input"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Ex : Je cherche un stage en informatique à Yaoundé sans expérience..."
        />
        <button type="submit" className="btn btn-primary" disabled={loading}>
          <Search size={16} />
          <span>{loading ? "Analyse IA..." : "PrimeSearch"}</span>
        </button>
      </form>
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          gap: "0.5rem",
          marginTop: "0.7rem",
          alignItems: "center",
        }}
      >
        <span style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>Essayer :</span>
        {EXAMPLE_QUERIES.map((ex) => (
          <button
            key={ex}
            type="button"
            onClick={() => {
              setQuery(ex);
              onSearch(ex);
            }}
            className="badge badge-blue"
            style={{ border: "none", cursor: "pointer" }}
          >
            {ex}
          </button>
        ))}
      </div>
    </div>
  );
}
