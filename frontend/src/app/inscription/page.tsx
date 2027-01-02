"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { CheckCircle2, Eye, EyeOff, ShieldCheck, Sparkles } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { SignupCelebration } from "@/components/SignupCelebration";
import { UserRole } from "@/types";

export default function RegisterPage() {
  const { register, verifyEmail, resendVerificationCode } = useAuth();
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
    accepted_privacy_policy: false,
  });
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [verificationEmail, setVerificationEmail] = useState<string | null>(null);
  const [code, setCode] = useState("");
  const [devCode, setDevCode] = useState<string | null>(null);
  const [resent, setResent] = useState(false);
  const [celebrate, setCelebrate] = useState<{ name: string; role: UserRole; href: string } | null>(null);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const params = new URLSearchParams(window.location.search);
    const emailParam = (params.get("email") || "").trim();
    if (emailParam) {
      setForm((prev) => ({ ...prev, email: emailParam }));
      if (params.get("verify") === "1") {
        setVerificationEmail(emailParam);
      }
    }
  }, []);

  const hrefForRole = (userRole: UserRole) =>
    userRole === "RECRUTEUR"
      ? "/espace/recruteur"
      : userRole === "PRESTATAIRE"
        ? "/espace/prestataire"
        : "/espace/candidat";

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const result = await register({ ...form, role });
      setVerificationEmail(result.email);
      setDevCode(result.dev_code ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur lors de l'inscription.");
    } finally {
      setLoading(false);
    }
  };

  const handleVerify = async (e: FormEvent) => {
    e.preventDefault();
    if (!verificationEmail) return;
    setError(null);
    setLoading(true);
    try {
      const user = await verifyEmail(verificationEmail, code.trim());
      setCelebrate({
        name: form.first_name,
        role: user.role as UserRole,
        href: hrefForRole(user.role as UserRole),
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Code invalide ou expiré.");
    } finally {
      setLoading(false);
    }
  };

  const handleResend = async () => {
    if (!verificationEmail) return;
    setError(null);
    setLoading(true);
    try {
      const result = await resendVerificationCode(verificationEmail);
      setDevCode(result.dev_code ?? null);
      setResent(true);
      setTimeout(() => setResent(false), 30000);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Impossible de renvoyer le code.");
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
            <span className="auth-aside-kicker"><Sparkles size={13} /> Rejoignez Prime Job</span>
            <h2>Un espace Intelligent pour chaque parcours.</h2>
            <p>
              Candidats, entreprises et prestataires : créez votre profil et profitez de l&apos;IA pour trouver, recruter ou proposer vos services.
            </p>
            <ul className="auth-points">
              <li><CheckCircle2 size={17} /> Offres, stages et services vérifiés</li>
              <li><CheckCircle2 size={17} /> Outils IA : CV, entretien, carrière</li>
              <li><CheckCircle2 size={17} /> Validation par code envoyé par email</li>
            </ul>
          </div>
          <span className="auth-aside-foot"><ShieldCheck size={13} style={{ verticalAlign: "-2px", marginRight: 6 }} /> Politique de confidentialité incluse</span>
        </aside>

        <section className="auth-panel">
          <span className="auth-kicker">Inscription</span>
          <h1 className="auth-title">Créer un compte Prime Job</h1>
          <p style={{ color: "var(--text-muted)", fontSize: "0.92rem", marginBottom: "1.25rem" }}>
            Choisissez votre profil pour accéder aux fonctionnalités adaptées.
          </p>

        {!verificationEmail && (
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
        )}

        {error && <div className="auth-error" role="alert">{error}</div>}

        {verificationEmail && !error && (
          <div className="auth-info" style={{ marginBottom: "0.9rem" }}>
            <p style={{ margin: 0, fontSize: "0.88rem", color: "var(--text-muted)" }}>
              Vous ne voyez pas l&apos;email ? Vérifiez vos <b>spams / courriers indésirables</b> (et l&apos;onglet <b>Promotions</b> sur Gmail). Cherchez « Prime Job - Votre code de vérification ».
            </p>
          </div>
        )}

        {verificationEmail && (
          <form onSubmit={handleVerify} style={{ display: "flex", flexDirection: "column", gap: "0.9rem" }}>
            <div className="auth-info">
              <strong>Vérification de votre adresse email</strong>
              <p style={{ margin: "0.35rem 0 0", fontSize: "0.9rem", color: "var(--text-muted)" }}>
                Nous avons envoyé un code à <b>{verificationEmail}</b>. Saisissez-le pour activer votre compte. Une fois validé, vous serez connecté automatiquement. Vérifiez aussi vos spams/courriers indésirables.
              </p>
              {devCode && (
                <p style={{ margin: "0.5rem 0 0", fontSize: "0.85rem" }}>
                  Code de développement : <b>{devCode}</b>
                </p>
              )}
            </div>
            <div>
              <label className="label">Code à 6 chiffres</label>
              <input
                className="input"
                inputMode="numeric"
                autoComplete="one-time-code"
                maxLength={6}
                required
                placeholder="123456"
                value={code}
                onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
              />
            </div>
            <button type="submit" className="btn btn-primary" disabled={loading || code.length !== 6}>
              {loading ? "Vérification..." : "Vérifier et activer mon compte"}
            </button>
            <button
              type="button"
              className="btn btn-outline"
              disabled={loading || resent}
              onClick={handleResend}
            >
              {resent ? "Code renvoyé" : "Renvoyer le code"}
            </button>
            {resent && (
              <p style={{ margin: 0, fontSize: "0.84rem", color: "var(--text-muted)" }}>
                Renvoi demandé. Les codes récents encore valides sont acceptés : si un premier email arrive avec un peu de retard, son code fonctionne aussi.
              </p>
            )}
            <button
              type="button"
              className="btn btn-outline"
              style={{ background: "transparent", border: "none", textDecoration: "underline", color: "var(--text-muted)" }}
              disabled={loading}
              onClick={() => {
                setVerificationEmail(null);
                setCode("");
                setError(null);
                setResent(false);
                if (typeof window !== "undefined") {
                  window.history.replaceState(null, "", "/inscription");
                }
              }}
            >
              Modifier l&apos;adresse email / Retour
            </button>
          </form>
        )}

        {!verificationEmail && (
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
            <div style={{ position: "relative" }}>
              <input
                type={showPassword ? "text" : "password"}
                className="input"
                required
                minLength={8}
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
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


          <label style={{ display: "flex", gap: "0.65rem", alignItems: "flex-start", marginTop: "0.85rem", fontSize: "0.9rem", color: "var(--text-muted)" }}>
            <input
              type="checkbox"
              checked={form.accepted_privacy_policy}
              onChange={(e) => setForm({ ...form, accepted_privacy_policy: e.target.checked })}
              required
              style={{ marginTop: "0.2rem", accentColor: "var(--violet)" }}
            />
            <span>
              J&apos;accepte la <Link href="/confidentialite" style={{ color: "var(--primary)", fontWeight: 700 }}>politique de confidentialité</Link> et les règles d&apos;utilisation de Prime Job.
            </span>
          </label>

          <button type="submit" className="btn btn-primary" disabled={loading || !form.accepted_privacy_policy}>
            {loading ? "Création..." : "Créer mon compte"}
          </button>
        </form>
        )}

        <p className="auth-switch">
          Déjà inscrit ?{" "}
          <Link href="/connexion" style={{ color: "var(--primary)", fontWeight: 700 }}>
            Se connecter
          </Link>
        </p>
        </section>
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
