import Link from "next/link";

export function Footer() {
  return (
    <footer className="footer">
      <div
        className="container"
        style={{
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "space-between",
          alignItems: "center",
          gap: "1rem",
        }}
      >
        <div>
          <img
            src="/logo.png"
            alt=""
            style={{ height: "22px", width: "auto", verticalAlign: "middle", marginRight: "0.45rem" }}
          />
          <strong style={{ color: "var(--text)" }}>Prime Job</strong> — Plateforme intelligente
          dédiée à l&apos;emploi, aux stages et aux services professionnels.
        </div>
        <div style={{ display: "flex", gap: "1.25rem" }}>
          <Link href="/opportunites">Offres & Stages</Link>
          <Link href="/services">Prestataires</Link>
          <Link href="/connexion">Espace membre</Link>
        </div>
      </div>
    </footer>
  );
}
