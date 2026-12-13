"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { useAuth } from "@/context/AuthContext";
import { SignupCelebration } from "@/components/SignupCelebration";
import { UserRole } from "@/types";

export default function RegisterPage() {
  const { register } = useAuth();
  const router = useRouter();
  const [role, setRole] = useState<UserRole>("CANDIDAT");
  const [form, setForm] = useState({
    first_name: "",
    last_name: "",
    email: "",
    password: "",
    city: "Yaoundé",
    phone: "",
    company_name: "",
    business_name: "",
  });
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [celebrate, setCelebrate] = useState<{ name: string; role: UserRole; href: string } | null>(null);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const user = await register({ ...form, role });
      const href =
        user.role === "RECRUTEUR"
          ? "/espace/recruteur"
          : user.role === "PRESTATAIRE"
            ? "/espace/prestataire"
            : "/espace/candidat";
      setCelebrate({ name: form.first_name, role: user.role as UserRole, href });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur lors de l'inscription.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container" style={{ maxWidth: "560px", paddingTop: "2.5rem" }}>
      <div className="card">
        <h1 style={{ fontSize: "1.5rem", fontWeight: 800, marginBottom: "0.35rem" }}>
          Créer un compte Prime Job
        </h1>
        <p style={{ color: "var(--text-muted)", fontSize: "0.92rem", marginBottom: "1.25rem" }}>
          Choisissez votre profil pour accéder aux fonctionnalités adaptées.
        </p>

        <div className="tabs">
          {(
            [
              { value: "CANDIDAT", label: "Candidat" },
              { value: "RECRUTEUR", label: "Entreprise / Recruteur" },
              { value: "PRESTATAIRE", label: "Prestataire" },
            ] as const
          ).map((r) => (
            <button
              key={r.value}
              type="button"
              className={`tab-btn ${role === r.value ? "active" : ""}`}
              onClick={() => setRole(r.value)}
            >
              {r.label}
            </button>
          ))}
        </div>

        {error && (
          <div className="card" style={{ background: "var(--danger-soft)", marginBottom: "1rem", padding: "0.75rem" }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "0.9rem" }}>
          <div className="grid grid-2">
            <div>
              <label className="label">Prénom</label>
              <input
                className="input"
                required
                value={form.first_name}
                onChange={(e) => setForm({ ...form, first_name: e.target.value })}
              />
            </div>
            <div>
              <label className="label">Nom</label>
              <input
                className="input"
                required
                value={form.last_name}
                onChange={(e) => setForm({ ...form, last_name: e.target.value })}
              />
            </div>
          </div>

          {role === "RECRUTEUR" && (
            <div>
              <label className="label">Nom de l&apos;entreprise</label>
              <input
                className="input"
                required
                placeholder="Ex: TechCam Solutions"
                value={form.company_name}
                onChange={(e) => setForm({ ...form, company_name: e.target.value })}
              />
            </div>
          )}

          {role === "PRESTATAIRE" && (
            <div>
              <label className="label">Nom commercial / Studio</label>
              <input
                className="input"
                placeholder="Ex: Fotso Design Studio"
                value={form.business_name}
                onChange={(e) => setForm({ ...form, business_name: e.target.value })}
              />
            </div>
          )}

          <div>
            <label className="label">Adresse email</label>
            <input
              type="email"
              className="input"
              required
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
            />
          </div>

          <div className="grid grid-2">
            <div>
              <label className="label">Ville</label>
              <input
                className="input"
                value={form.city}
                onChange={(e) => setForm({ ...form, city: e.target.value })}
              />
            </div>
            <div>
              <label className="label">Téléphone</label>
              <input
                className="input"
                placeholder="+237 ..."
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
              />
            </div>
          </div>

          <div>
            <label className="label">Mot de passe (8 caractères minimum)</label>
            <input
              type="password"
              className="input"
              required
              minLength={8}
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
            />
          </div>

          <button type="submit" className="btn btn-primary" disabled={loading}>
            {loading ? "Création..." : "Créer mon compte"}
          </button>
        </form>

        <p style={{ marginTop: "1.25rem", fontSize: "0.9rem", color: "var(--text-muted)" }}>
          Déjà inscrit ?{" "}
          <Link href="/connexion" style={{ color: "var(--primary)", fontWeight: 600 }}>
            Se connecter
          </Link>
        </p>
      </div>

      {celebrate && (
        <SignupCelebration
          firstName={celebrate.name}
          role={celebrate.role}
          onDone={() => {
            const href = celebrate.href;
            setCelebrate(null);
            router.push(href);
          }}
        />
      )}
    </div>
  );
}
