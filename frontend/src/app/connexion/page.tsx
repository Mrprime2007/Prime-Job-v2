"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { CheckCircle2, Eye, EyeOff, ShieldCheck, Sparkles } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { ApiError } from "@/lib/api";

export default function LoginPage() {
  const { login } = useAuth();
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const user = await login(email, password);
      if (user.role === "RECRUTEUR") router.push("/espace/recruteur");
      else if (user.role === "PRESTATAIRE") router.push("/espace/prestataire");
      else if (user.role === "ADMIN") router.push("/espace/admin");
      else router.push("/espace/candidat");
    } catch (err) {
      if (
        err instanceof ApiError &&
        (err.data?.code === "email_not_verified" || err.status === 403)
      ) {
        router.push(`/inscription?verify=1&email=${encodeURIComponent(email.trim())}`);
        return;
      }
      setError(err instanceof Error ? err.message : "Identifiants invalides.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container auth-page">
      <div className="auth-shell">
        <aside className="auth-aside">
          <div className="auth-aside-brand">
            <span className="brand-mark">
              <img src="/logo.png" alt="" className="brand-logo" />
            </span>
            <strong>Prime Job</strong>
          </div>
          <div className="auth-aside-body">
            <span className="auth-aside-kicker"><Sparkles size={13} /> Espace sécurisé</span>
            <h2>Reprenez là où votre carrière s&apos;arrête.</h2>
            <p>
              Retrouvez vos offres, candidatures, services et outils IA dans un espace unique, pensé pour les talents et les entreprises au Cameroun.
            </p>
            <ul className="auth-points">
              <li><CheckCircle2 size={17} /> PrimeMatch, PrimeCV, PrimeInterview & PrimeCareer</li>
              <li><CheckCircle2 size={17} /> Messagerie directe et suivi de candidatures</li>
              <li><CheckCircle2 size={17} /> Profils vérifiés et données protégées</li>
            </ul>
          </div>
          <span className="auth-aside-foot"><ShieldCheck size={13} style={{ verticalAlign: "-2px", marginRight: 6 }} /> Connexion chiffrée · Prime Job</span>
        </aside>

        <section className="auth-panel">
          <span className="auth-kicker">Bienvenue</span>
          <h1 className="auth-title">Connexion</h1>
          <p style={{ color: "var(--text-muted)", fontSize: "0.92rem", marginBottom: "1.35rem" }}>
            Accédez à votre espace personnel Prime Job.
          </p>

          {error && <div className="auth-error" role="alert">{error}</div>}

          <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: "0.95rem" }}>
            <div>
              <label className="label">Adresse email</label>
              <input
                type="email"
                className="input"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>
            <div>
              <label className="label">Mot de passe</label>
              <div style={{ position: "relative" }}>
                <input
                  type={showPassword ? "text" : "password"}
                  className="input"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  style={{ paddingRight: "2.6rem" }}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  aria-label={showPassword ? "Masquer le mot de passe" : "Afficher le mot de passe"}
                  style={{ position: "absolute", right: "0.6rem", top: "50%", transform: "translateY(-50%)", background: "none", border: "none", cursor: "pointer", color: "var(--text-muted)", padding: "0.2rem", display: "inline-flex" }}
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </div>
            <button type="submit" className="btn btn-primary" disabled={loading} style={{ marginTop: "0.25rem" }}>
              {loading ? "Connexion..." : "Se connecter"}
            </button>
          </form>

          <p className="auth-switch">
            Pas encore de compte ?{" "}
            <Link href="/inscription" style={{ color: "var(--primary)", fontWeight: 700 }}>
              Créer un compte
            </Link>
          </p>
        </section>
      </div>
    </div>
  );
}
