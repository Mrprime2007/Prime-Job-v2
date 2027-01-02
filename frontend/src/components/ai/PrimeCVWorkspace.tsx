"use client";

import { useMemo, useState } from "react";
import { Copy, Download, FileText, Loader2, Printer, Sparkles, Wand2 } from "lucide-react";
import { apiFetch } from "@/lib/api";
import {
  copyToClipboard,
  downloadHtmlFile,
  downloadTextFile,
  slugifyFilename,
} from "@/lib/text";
import type {
  CandidateProfile,
  CVStyleOption,
  CVTypeOption,
  JobFamilyOption,
  Opportunity,
  PrimeCVResult,
} from "@/types";
import { CVDocumentPreview, cvDocumentToHtml, cvDocumentToText } from "./CVDocumentPreview";

const SENIORITY_OPTIONS = [
  { value: "", label: "Détection automatique" },
  { value: "stage", label: "Stage / alternance" },
  { value: "junior", label: "Débutant (0–2 ans)" },
  { value: "confirme", label: "Confirmé (3–5 ans)" },
  { value: "senior", label: "Senior (6–10 ans)" },
  { value: "lead", label: "Lead / Manager (10 ans et +)" },
];

interface Props {
  families: JobFamilyOption[];
  cvTypes: CVTypeOption[];
  cvStyles: CVStyleOption[];
  opportunities: Opportunity[];
  profile: CandidateProfile | null;
}

export function PrimeCVWorkspace({ families, cvTypes, cvStyles, opportunities, profile }: Props) {
  const [targetRole, setTargetRole] = useState(profile?.headline || "");
  const [sector, setSector] = useState("");
  const [familyId, setFamilyId] = useState("");
  const [seniority, setSeniority] = useState("");
  const [cvType, setCvType] = useState("");
  const [cvStyle, setCvStyle] = useState("moderne");
  const [opportunitySlug, setOpportunitySlug] = useState("");
  const [rawText, setRawText] = useState("");
  const [includePhoto, setIncludePhoto] = useState(false);
  const [result, setResult] = useState<PrimeCVResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [savingProfile, setSavingProfile] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const fileName = useMemo(() => {
    const who = result?.cv_document.full_name || profile?.user.full_name || "prime-job";
    return `cv-${slugifyFilename(who)}`;
  }, [result, profile]);

  const handleOpportunity = (slug: string) => {
    setOpportunitySlug(slug);
    const opp = opportunities.find((item) => item.slug === slug);
    if (opp) {
      setTargetRole(opp.title);
      setSector(opp.domain || "");
    }
  };

  const generate = async () => {
    setLoading(true);
    setError(null);
    setNotice(null);
    try {
      const res = await apiFetch<PrimeCVResult>("/ai/primecv/", {
        method: "POST",
        body: JSON.stringify({
          raw_text: rawText,
          target_role: targetRole,
          sector,
          job_family: familyId,
          seniority,
          cv_type: cvType || undefined,
          cv_style: cvStyle || undefined,
          opportunity_slug: opportunitySlug || undefined,
          include_photo: includePhoto,
        }),
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur lors de la génération du CV.");
    } finally {
      setLoading(false);
    }
  };

  const buildCvPdfBlob = async (): Promise<Blob> => {
    if (!result) throw new Error("Aucun CV généré.");
    const { jsPDF } = await import("jspdf");
    const doc = result.cv_document;
      const pdf = new jsPDF({ unit: "pt", format: "a4" });
      const pageW = pdf.internal.pageSize.getWidth();
      const pageH = pdf.internal.pageSize.getHeight();
      const margin = 40;
      const maxW = pageW - margin * 2;
      let y = margin;

      const ensure = (need = 14) => {
        if (y + need > pageH - margin) {
          pdf.addPage();
          y = margin;
        }
      };
      const write = (text: string, opts?: { size?: number; bold?: boolean; color?: [number, number, number]; gap?: number; indent?: number }) => {
        const size = opts?.size ?? 10;
        const gap = opts?.gap ?? 4;
        const indent = opts?.indent ?? 0;
        pdf.setFont("helvetica", opts?.bold ? "bold" : "normal");
        pdf.setFontSize(size);
        if (opts?.color) pdf.setTextColor(opts.color[0], opts.color[1], opts.color[2]);
        else pdf.setTextColor(30, 30, 30);
        const lines = pdf.splitTextToSize(text || "", maxW - indent) as string[];
        lines.forEach((line) => {
          ensure(size + 2);
          pdf.text(line, margin + indent, y);
          y += size + 2;
        });
        y += gap;
      };

      write(doc.full_name || "Prénom Nom", { size: 18, bold: true, color: [76, 29, 149], gap: 2 });
      write(doc.headline || "", { size: 11, bold: true, color: [109, 40, 217], gap: 4 });
      const contact = [doc.contact.email, doc.contact.phone, doc.contact.city, doc.contact.linkedin_url, doc.contact.portfolio_url].filter(Boolean).join(" | ");
      if (contact) write(contact, { size: 9, color: [90, 90, 90], gap: 8 });
      pdf.setDrawColor(109, 40, 217);
      pdf.line(margin, y, pageW - margin, y);
      y += 10;

      doc.sections.forEach((section) => {
        ensure(28);
        write(section.title.toUpperCase(), { size: 10.5, bold: true, color: [76, 29, 149], gap: 4 });
        if (section.type === "profil" && section.content) write(section.content, { size: 9.5, gap: 6 });
        if (section.type === "competences") {
          section.groups?.forEach((g) => write(`${g.label} : ${g.items.join(" • ")}`, { size: 9.5, gap: 3 }));
          y += 3;
        }
        if (section.type === "experiences") {
          section.items?.forEach((item: any) => {
            if (!item || !("bullets" in item)) return;
            const head = [item.title, item.company].filter(Boolean).join(" — ");
            const period = item.period ? ` (${item.period})` : "";
            if (head || period) write(`${head}${period}`, { size: 9.8, bold: true, gap: 2 });
            (item.bullets || []).forEach((b: string) => write(`• ${b}`, { size: 9.3, gap: 2, indent: 10 }));
            y += 2;
          });
        }
        if (section.type === "formation") {
          section.items?.forEach((item: any) => {
            if (!item || !("degree" in item)) return;
            const line = [item.degree, item.school, item.year].filter(Boolean).join(" — ");
            if (line) write(line, { size: 9.5, gap: 3 });
          });
          y += 2;
        }
        if (section.type === "langues") {
          const vals = (section.items || []).map((v: any) => (typeof v === "string" ? v : "")).filter(Boolean);
          if (vals.length) write(vals.join(" • "), { size: 9.5, gap: 4 });
        }
        if (section.type === "video") {
          (section.items || []).forEach((v: any) => { if (typeof v === "string" && v) write(`• ${v}`, { size: 9.2, gap: 2, indent: 8 }); });
        }
        y += 4;
      });

    return pdf.output("blob");
  };

  const saveToProfile = async () => {
    if (!result) return;
    setSavingProfile(true);
    setNotice(null);
    try {
      const blob = await buildCvPdfBlob();
      const form = new FormData();
      form.append("cv_file", blob, `${fileName}.pdf`);
      await apiFetch("/auth/profile/candidate/", { method: "PATCH", body: form });
      setNotice("CV enregistré dans votre profil (PDF). Vous pouvez aussi le télécharger ci-dessous.");
    } catch (err) {
      setNotice(err instanceof Error ? `Enregistrement impossible : ${err.message}` : "Enregistrement impossible.");
    } finally {
      setSavingProfile(false);
    }
  };

  const downloadPdf = async () => {
    if (!result) return;
    try {
      const blob = await buildCvPdfBlob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `${fileName}.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 3000);
      setNotice("CV téléchargé en PDF (avec les textes optimisés par Gemini).");
    } catch (err) {
      setNotice(err instanceof Error ? `Téléchargement PDF impossible : ${err.message}` : "Téléchargement PDF impossible.");
    }
  };

  const copyCv = async () => {
    if (!result) return;
    const ok = await copyToClipboard(cvDocumentToText(result.cv_document));
    setNotice(ok ? "CV copié dans le presse-papiers." : "Impossible de copier automatiquement.");
  };

  const downloadTxt = () => {
    if (!result) return;
    downloadTextFile(`${fileName}.txt`, cvDocumentToText(result.cv_document));
    setNotice("CV téléchargé au format texte.");
  };

  const downloadHtml = () => {
    if (!result) return;
    downloadHtmlFile(`${fileName}.html`, cvDocumentToHtml(result.cv_document, includePhoto));
    setNotice("CV téléchargé au format HTML imprimable.");
  };

  const printCv = () => {
    if (!result) return;
    const win = window.open("", "_blank", "width=900,height=1000");
    if (!win) {
      setNotice("Autorisez les fenêtres surgissantes pour imprimer.");
      return;
    }
    win.document.write(cvDocumentToHtml(result.cv_document, includePhoto));
    win.document.close();
    win.focus();
    win.print();
  };

  return (
    <div className="ai-workbench">
      <div className="card ai-workbench-form">
        <div>
          <h3 style={{ fontWeight: 700, display: "flex", alignItems: "center", gap: "0.45rem" }}>
            <FileText size={18} /> PrimeCV — générateur de CV
          </h3>
          <p style={{ fontSize: "0.85rem", color: "var(--text-muted)", marginTop: "0.3rem" }}>
            Le CV est adapté au métier visé : rubriques, compétences et vocabulaire changent selon la famille
            de métiers. Aucune information n&apos;est inventée.
          </p>
        </div>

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
            <label className="label">Secteur</label>
            <input
              className="input"
              value={sector}
              onChange={(e) => setSector(e.target.value)}
              placeholder="Ex : Éducation"
            />
          </div>
        </div>

        <div className="ai-field-row">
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
          <div>
            <label className="label">Niveau d&apos;expérience</label>
            <select className="select" value={seniority} onChange={(e) => setSeniority(e.target.value)}>
              {SENIORITY_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="ai-field-row">
          <div>
            <label className="label">Type de CV</label>
            <select className="select" value={cvType} onChange={(e) => setCvType(e.target.value)}>
              <option value="">Détection automatique</option>
              {cvTypes.map((type) => (
                <option key={type.id} value={type.id}>
                  {type.label}
                </option>
              ))}
            </select>
            {(() => {
              const selected = cvTypes.find((type) => type.id === cvType);
              return selected ? (
                <p className="field-hint">{selected.description}</p>
              ) : (
                <p className="field-hint">PrimeCV choisit le type le plus adapté à votre parcours.</p>
              );
            })()}
          </div>
          <div>
            <label className="label">Modèle visuel</label>
            <select className="select" value={cvStyle} onChange={(e) => setCvStyle(e.target.value)}>
              {cvStyles.map((style) => (
                <option key={style.id} value={style.id}>
                  {style.label}
                </option>
              ))}
            </select>
            <p className="field-hint">
              {cvStyles.find((style) => style.id === cvStyle)?.description ||
                "Modèle moderne, lisible sur mobile et à l'impression."}
            </p>
          </div>
        </div>

        <label style={{ display: "flex", gap: "0.6rem", alignItems: "flex-start", fontSize: "0.86rem", color: "var(--text-muted)", cursor: "pointer" }}>
          <input type="checkbox" checked={includePhoto} onChange={(e) => setIncludePhoto(e.target.checked)} style={{ marginTop: 3 }} />
          <span>
            Inclure ma photo de profil (si disponible). {cvStyle === "ats" ? "La photo est masquée automatiquement pour le modèle ATS." : "Recommandé uniquement si l'offre le demande."}
          </span>
        </label>

        <div>
          <label className="label">Éléments à intégrer (optionnel)</label>
          <textarea
            className="textarea"
            rows={5}
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
            placeholder="Collez ici un extrait de votre CV, vos missions ou vos réalisations. Votre profil (titre, compétences, expériences, formation, langues) est récupéré automatiquement."
          />
        </div>

        <button type="button" onClick={generate} className="btn btn-primary" disabled={loading}>
          {loading ? <Loader2 size={16} className="spin" /> : <Wand2 size={16} />}
          <span>{loading ? "Rédaction par Gemini en cours..." : "Générer mon CV ciblé"}</span>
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
            <Sparkles size={30} color="var(--primary)" style={{ margin: "0 auto 0.6rem" }} />
            <h3 style={{ fontWeight: 700 }}>Votre CV professionnel en un clic</h3>
            <p style={{ color: "var(--text-muted)", fontSize: "0.9rem", maxWidth: "460px", margin: "0.4rem auto 0" }}>
              Choisissez un poste (ou une offre), puis lancez la génération. L&apos;aperçu, le téléchargement et
              l&apos;impression apparaîtront ici.
            </p>
          </div>
        ) : (
          <>
            <div className="card" style={{ display: "flex", flexDirection: "column", gap: "0.85rem" }}>
              <div className="doc-meta-grid">
                <div className="doc-meta-tile">
                  <span style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>Score de complétude</span>
                  <strong>{result.completeness_score}%</strong>
                </div>
                <div className="doc-meta-tile">
                  <span style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>Famille détectée</span>
                  <strong style={{ fontSize: "0.92rem" }}>{result.job_family.label}</strong>
                </div>
                <div className="doc-meta-tile">
                  <span style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>Niveau</span>
                  <strong style={{ fontSize: "0.92rem" }}>{result.seniority.label}</strong>
                </div>
                <div className="doc-meta-tile">
                  <span style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>Type de CV</span>
                  <strong style={{ fontSize: "0.92rem" }}>{result.cv_type?.label}</strong>
                </div>
                <div className="doc-meta-tile">
                  <span style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>Modèle</span>
                  <strong style={{ fontSize: "0.92rem" }}>{result.cv_style?.label}</strong>
                </div>
              </div>

              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "0.6rem", flexWrap: "wrap" }}>
                <span
                  className="badge"
                  style={{
                    background: result.ai_source === "gemini" ? "var(--primary-soft)" : "transparent",
                    color: result.ai_source === "gemini" ? "var(--primary)" : "var(--text-muted)",
                    border: "1px solid var(--border)",
                  }}
                >
                  {result.ai_source === "gemini"
                    ? `Optimisé par Gemini${result.ai_model ? ` (${result.ai_model})` : ""}`
                    : "Optimisation par le moteur local (Gemini non utilisé sur cette génération)"}
                </span>
              </div>

              <div className="doc-actions">
                <button type="button" className="btn btn-primary btn-sm" onClick={downloadPdf}>
                  <Download size={14} /> Télécharger PDF
                </button>
                <button type="button" className="btn btn-secondary btn-sm" onClick={printCv}>
                  <Printer size={14} /> Imprimer / PDF
                </button>
                <button type="button" className="btn btn-secondary btn-sm" onClick={saveToProfile} disabled={savingProfile}>
                  {savingProfile ? <Loader2 size={14} className="spin" /> : <Download size={14} />} {savingProfile ? "Enregistrement..." : "Enregistrer dans mon profil (PDF)"}
                </button>
                <button type="button" className="btn btn-secondary btn-sm" onClick={copyCv}>
                  <Copy size={14} /> Copier
                </button>
                <button type="button" className="btn btn-secondary btn-sm" onClick={downloadTxt}>
                  <Download size={14} /> Texte (.txt)
                </button>
                <button type="button" className="btn btn-secondary btn-sm" onClick={downloadHtml}>
                  <Download size={14} /> Imprimable (.html)
                </button>
              </div>
            </div>

            <CVDocumentPreview doc={result.cv_document} showPhoto={includePhoto} />

            {(result.recommendations.length > 0 ||
              result.tailoring_tips.length > 0 ||
              result.suggested_skills.length > 0) && (
              <div className="card" style={{ display: "flex", flexDirection: "column", gap: "0.75rem" }}>
                {result.recommendations.length > 0 && (
                  <div>
                    <strong>Recommandations</strong>
                    <ul className="doc-list">
                      {result.recommendations.map((item) => (
                        <li key={item}>{item}</li>
                      ))}
                    </ul>
                  </div>
                )}
                {result.tailoring_tips.length > 0 && (
                  <div>
                    <strong>Conseils de ciblage</strong>
                    <ul className="doc-list">
                      {result.tailoring_tips.map((item) => (
                        <li key={item}>{item}</li>
                      ))}
                    </ul>
                  </div>
                )}
                {result.suggested_skills.length > 0 && (
                  <div>
                    <strong>Compétences à envisager</strong>
                    <div className="chip-row" style={{ marginTop: "0.35rem" }}>
                      {result.suggested_skills.map((skill) => (
                        <span key={skill} className="badge badge-blue">
                          {skill}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
                {result.suggested_certifications.length > 0 && (
                  <div>
                    <strong>Certifications utiles</strong>
                    <div className="chip-row" style={{ marginTop: "0.35rem" }}>
                      {result.suggested_certifications.map((cert) => (
                        <span key={cert} className="badge badge-gray">
                          {cert}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
