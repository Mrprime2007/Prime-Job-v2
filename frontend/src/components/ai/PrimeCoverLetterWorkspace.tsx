"use client";

import { useState } from "react";
import { Copy, Download, Loader2, Mail, Printer, Send, Sparkles } from "lucide-react";
import { apiFetch } from "@/lib/api";
import {
  copyToClipboard,
  downloadHtmlFile,
  downloadTextFile,
  escapeHtml,
  slugifyFilename,
} from "@/lib/text";
import type {
  CandidateProfile,
  CoverLetterResult,
  JobFamilyOption,
  Opportunity,
} from "@/types";

interface Props {
  families: JobFamilyOption[];
  opportunities: Opportunity[];
  profile: CandidateProfile | null;
}

function letterToHtml(letter: CoverLetterResult): string {
  const paragraphs = letter.full_text
    .split(/\n{2,}/)
    .map((block) => `<p>${escapeHtml(block).replace(/\n/g, "<br />")}</p>`)
    .join("\n");
  return `<!doctype html>
<html lang="${letter.language}">
<head>
<meta charset="utf-8" />
<title>${escapeHtml(letter.subject)}</title>
<style>
  body { font-family: Georgia, "Times New Roman", serif; color: #111827; max-width: 780px; margin: 2.5rem auto; padding: 0 1.5rem; line-height: 1.7; font-size: 15px; }
  p { margin: 0 0 1rem; }
  @media print { body { margin: 0; } }
</style>
</head>
<body>
${paragraphs}
</body>
</html>`;
}

export function PrimeCoverLetterWorkspace({ families, opportunities, profile }: Props) {
  const [opportunitySlug, setOpportunitySlug] = useState("");
  const [targetRole, setTargetRole] = useState(profile?.headline || "");
  const [familyId, setFamilyId] = useState("");
  const [language, setLanguage] = useState<"fr" | "en">("fr");
  const [companyName, setCompanyName] = useState("");
  const [companySector, setCompanySector] = useState("");
  const [companyCity, setCompanyCity] = useState("");
  const [companyDescription, setCompanyDescription] = useState("");
  const [recipientName, setRecipientName] = useState("");
  const [availability, setAvailability] = useState("");
  const [motivation, setMotivation] = useState("");
  const [result, setResult] = useState<CoverLetterResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const handleOpportunity = (slug: string) => {
    setOpportunitySlug(slug);
    const opp = opportunities.find((item) => item.slug === slug);
    if (opp) {
      setTargetRole(opp.title);
      setCompanyName(opp.company?.name || "");
      setCompanySector(opp.company?.sector || "");
      setCompanyCity(opp.company?.city || "");
    }
  };

  const generate = async () => {
    setLoading(true);
    setError(null);
    setNotice(null);
    try {
      const res = await apiFetch<CoverLetterResult>("/ai/primecoverletter/", {
        method: "POST",
        body: JSON.stringify({
          target_role: targetRole,
          job_family: familyId,
          language,
          company_name: companyName,
          company_sector: companySector,
          company_city: companyCity,
          company_description: companyDescription,
          recipient_name: recipientName,
          availability,
          motivation,
          opportunity_slug: opportunitySlug || undefined,
        }),
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur lors de la génération de la lettre.");
    } finally {
      setLoading(false);
    }
  };

  const copyLetter = async () => {
    if (!result) return;
    const ok = await copyToClipboard(result.full_text);
    setNotice(ok ? "Lettre copiée dans le presse-papiers." : "Impossible de copier automatiquement.");
  };

  const downloadTxt = () => {
    if (!result) return;
    const who = result.sender.name;
    downloadTextFile(`lettre-${slugifyFilename(who)}.txt`, result.full_text);
    setNotice("Lettre téléchargée au format texte.");
  };

  const downloadHtml = () => {
    if (!result) return;
    const who = result.sender.name;
    downloadHtmlFile(`lettre-${slugifyFilename(who)}.html`, letterToHtml(result));
    setNotice("Lettre téléchargée au format HTML imprimable.");
  };

  const printLetter = () => {
    if (!result) return;
    const win = window.open("", "_blank", "width=900,height=1000");
    if (!win) {
      setNotice("Autorisez les fenêtres surgissantes pour imprimer.");
      return;
    }
    win.document.write(letterToHtml(result));
    win.document.close();
    win.focus();
    win.print();
  };

  return (
    <div className="ai-workbench">
      <div className="card ai-workbench-form">
        <div>
          <h3 style={{ fontWeight: 700, display: "flex", alignItems: "center", gap: "0.45rem" }}>
            <Mail size={18} /> PrimeLettre — lettre de motivation
          </h3>
          <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", marginTop: "0.3rem" }}>
            Structure conforme aux usages internationaux : coordonnées, date, objet, corps et formule de
            politesse. Les informations manquantes sont signalées sans être inventées.
          </p>
        </div>

        <div className="ai-field-row">
          <div>
            <label className="label">Offre ciblée (optionnel)</label>
            <select
              className="select"
              value={opportunitySlug}
              onChange={(e) => handleOpportunity(e.target.value)}
            >
              <option value="">Aucune offre spécifique</option>
              {opportunities.map((opp) => (
                <option key={opp.slug} value={opp.slug}>
                  {opp.title} — {opp.company?.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="label">Langue</label>
            <select
              className="select"
              value={language}
              onChange={(e) => setLanguage(e.target.value as "fr" | "en")}
            >
              <option value="fr">Français</option>
              <option value="en">English</option>
            </select>
          </div>
        </div>

        <div className="ai-field-row">
          <div>
            <label className="label">Poste visé</label>
            <input
              className="input"
              value={targetRole}
              onChange={(e) => setTargetRole(e.target.value)}
              placeholder="Ex : Enseignant de mathématiques"
            />
          </div>
          <div>
            <label className="label">Famille de métiers</label>
            <select className="select" value={familyId} onChange={(e) => setFamilyId(e.target.value)}>
              <option value="">Détection automatique</option>
              {families.map((family) => (
                <option key={family.id} value={family.id}>
                  {family.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="ai-field-row">
          <div>
            <label className="label">Entreprise</label>
            <input
              className="input"
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
              placeholder="Nom de l'entreprise"
            />
          </div>
          <div>
            <label className="label">Destinataire (optionnel)</label>
            <input
              className="input"
              value={recipientName}
              onChange={(e) => setRecipientName(e.target.value)}
              placeholder="Ex : Mme la Directrice"
            />
          </div>
        </div>

        <div className="ai-field-row">
          <div>
            <label className="label">Secteur de l&apos;entreprise</label>
            <input
              className="input"
              value={companySector}
              onChange={(e) => setCompanySector(e.target.value)}
              placeholder="Ex : Éducation"
            />
          </div>
          <div>
            <label className="label">Ville de l&apos;entreprise</label>
            <input
              className="input"
              value={companyCity}
              onChange={(e) => setCompanyCity(e.target.value)}
              placeholder="Ex : Yaoundé"
            />
          </div>
        </div>

        <div>
          <label className="label">Présentation de l&apos;entreprise (optionnel)</label>
          <textarea
            className="textarea"
            rows={3}
            value={companyDescription}
            onChange={(e) => setCompanyDescription(e.target.value)}
            placeholder="Un élément vérifiable : activité, projet, valeurs…"
          />
        </div>

        <div className="ai-field-row">
          <div>
            <label className="label">Disponibilité</label>
            <input
              className="input"
              value={availability}
              onChange={(e) => setAvailability(e.target.value)}
              placeholder="Ex : immédiate, sous 1 mois"
            />
          </div>
          <div>
            <label className="label">Motivation personnelle (optionnel)</label>
            <input
              className="input"
              value={motivation}
              onChange={(e) => setMotivation(e.target.value)}
              placeholder="Raison personnelle de postuler"
            />
          </div>
        </div>

        <button type="button" onClick={generate} className="btn btn-primary" disabled={loading}>
          {loading ? <Loader2 size={16} className="spin" /> : <Send size={16} />}
          <span>{loading ? "Rédaction..." : "Rédiger ma lettre"}</span>
        </button>

        {error && (
          <div className="card" style={{ background: "var(--danger-soft)", borderColor: "transparent", padding: "0.75rem" }}>
            {error}
          </div>
        )}
        {notice && (
          <div className="card" style={{ background: "var(--accent-soft)", borderColor: "transparent", padding: "0.75rem", fontSize: "0.86rem" }}>
            {notice}
          </div>
        )}
      </div>

      <div className="ai-workbench-main">
        {!result ? (
          <div className="card" style={{ textAlign: "center", padding: "2.5rem 1.5rem" }}>
            <Mail size={30} color="var(--primary)" style={{ margin: "0 auto 0.6rem" }} />
            <h3 style={{ fontWeight: 700 }}>Une lettre prête à envoyer</h3>
            <p style={{ color: "var(--text-muted)", fontSize: "0.9rem", maxWidth: "460px", margin: "0.4rem auto 0" }}>
              Renseignez le poste et l&apos;entreprise, puis générez une lettre cohérente avec votre profil et
              l&apos;offre visée.
            </p>
          </div>
        ) : (
          <>
            <div className="card" style={{ display: "flex", flexDirection: "column", gap: "0.85rem" }}>
              <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem" }}>
                <div>
                  <strong>{result.subject}</strong>
                  <div style={{ fontSize: "0.82rem", color: "var(--text-muted)" }}>
                    {result.word_count} mots • Famille : {result.job_family.label} • Langue :{" "}
                    {result.language.toUpperCase()}
                  </div>
                </div>
                <span className={`badge ${result.word_count <= 400 ? "badge-green" : "badge-amber"}`}>
                  {result.word_count <= 400 ? "1 page" : "À raccourcir"}
                </span>
                {result.ai_polished && (
                  <span className="badge badge-blue">
                    <Sparkles size={12} aria-hidden="true" /> Affiné par Gemini
                  </span>
                )}
              </div>

              <div className="doc-actions">
                <button type="button" className="btn btn-secondary btn-sm" onClick={copyLetter}>
                  <Copy size={14} /> Copier
                </button>
                <button type="button" className="btn btn-secondary btn-sm" onClick={downloadTxt}>
                  <Download size={14} /> Texte (.txt)
                </button>
                <button type="button" className="btn btn-secondary btn-sm" onClick={downloadHtml}>
                  <Download size={14} /> Imprimable (.html)
                </button>
                <button type="button" className="btn btn-primary btn-sm" onClick={printLetter}>
                  <Printer size={14} /> Imprimer / PDF
                </button>
              </div>

              {result.warnings.length > 0 && (
                <div className="letter-warning">
                  <strong>Informations à compléter</strong>
                  <ul>
                    {result.warnings.map((warning) => (
                      <li key={warning}>{warning}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>

            <div className="letter-paper" aria-label="Aperçu de la lettre de motivation">
              {result.full_text}
            </div>

            <div className="card" style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
              <strong>Structure de la lettre</strong>
              <div className="letter-structure">
                {result.structure.map((block) => (
                  <div key={block.label} className="letter-structure-block">
                    <strong>{block.label}</strong>
                    {block.content}
                  </div>
                ))}
              </div>
              {result.tips.length > 0 && (
                <div>
                  <strong>Conseils</strong>
                  <ul className="doc-list">
                    {result.tips.map((tip) => (
                      <li key={tip}>{tip}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
