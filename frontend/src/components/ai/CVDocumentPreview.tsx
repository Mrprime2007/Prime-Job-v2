import type {
  CVEducationItem,
  CVExperienceItem,
  CVDocument,
} from "@/types";
import { escapeHtml } from "@/lib/text";

function isExperience(item: unknown): item is CVExperienceItem {
  return typeof item === "object" && item !== null && "bullets" in item;
}

function isEducation(item: unknown): item is CVEducationItem {
  return typeof item === "object" && item !== null && "degree" in item;
}

export function CVDocumentPreview({ doc }: { doc: CVDocument }) {
  const contact = [doc.contact.email, doc.contact.phone, doc.contact.city, doc.contact.linkedin_url, doc.contact.portfolio_url].filter(
    Boolean
  );

  return (
    <article className="cv-paper" aria-label="Aperçu du CV généré">
      <header className="cv-paper-header">
        <h2 className="cv-paper-name">{doc.full_name || "Prénom Nom"}</h2>
        <p className="cv-paper-headline">{doc.headline}</p>
        {contact.length > 0 && (
          <div className="cv-paper-contact">
            {contact.map((line) => (
              <span key={line}>{line}</span>
            ))}
          </div>
        )}
      </header>

      {doc.sections.map((section) => (
        <section key={section.type} className="cv-paper-section">
          <h3>{section.title}</h3>

          {section.type === "profil" && <p>{section.content}</p>}

          {section.type === "competences" &&
            section.groups?.map((group) => (
              <div key={group.label} className="cv-paper-group">
                <strong>{group.label}</strong>
                <p>{group.items.join(" • ")}</p>
              </div>
            ))}

          {section.type === "experiences" &&
            section.items?.map((item, index) => {
              if (!isExperience(item)) return null;
              return (
                <div key={`${item.title}-${index}`} className="cv-paper-item">
                  <div className="cv-paper-item-head">
                    <div>
                      <div className="cv-paper-item-title">{item.title || "Expérience"}</div>
                      {item.company && <div className="cv-paper-item-sub">{item.company}</div>}
                    </div>
                    {item.period && <div className="cv-paper-item-period">{item.period}</div>}
                  </div>
                  {item.bullets.length > 0 && (
                    <ul>
                      {item.bullets.map((bullet, i) => (
                        <li key={i}>{bullet}</li>
                      ))}
                    </ul>
                  )}
                </div>
              );
            })}

          {section.type === "formation" &&
            section.items?.map((item, index) => {
              if (!isEducation(item)) return null;
              return (
                <div key={`${item.degree}-${index}`} className="cv-paper-item">
                  <div className="cv-paper-item-head">
                    <div>
                      <div className="cv-paper-item-title">{item.degree}</div>
                      {item.school && <div className="cv-paper-item-sub">{item.school}</div>}
                    </div>
                    {item.year && <div className="cv-paper-item-period">{item.year}</div>}
                  </div>
                </div>
              );
            })}

          {section.type === "langues" && (
            <p>{section.items?.map((item) => (typeof item === "string" ? item : "")).filter(Boolean).join(" • ")}</p>
          )}
        </section>
      ))}

      {doc.ats_keywords.length > 0 && (
        <footer className="cv-paper-keywords">
          <strong>Mots-clés ATS :</strong> {doc.ats_keywords.join(", ")}
        </footer>
      )}
    </article>
  );
}

/** Version texte brut, pratique pour coller dans un formulaire ou un e-mail. */
export function cvDocumentToText(doc: CVDocument): string {
  const lines: string[] = [];
  lines.push(doc.full_name || "Prénom Nom");
  if (doc.headline) lines.push(doc.headline);
  const contact = [doc.contact.email, doc.contact.phone, doc.contact.city, doc.contact.linkedin_url, doc.contact.portfolio_url].filter(Boolean);
  if (contact.length) lines.push(contact.join(" | "));
  lines.push("");

  doc.sections.forEach((section) => {
    lines.push(`== ${section.title.toUpperCase()} ==`);
    if (section.type === "profil" && section.content) {
      lines.push(section.content);
    }
    if (section.type === "competences") {
      section.groups?.forEach((group) => {
        lines.push(`${group.label} : ${group.items.join(", ")}`);
      });
    }
    if (section.type === "experiences") {
      section.items?.forEach((item) => {
        if (!isExperience(item)) return;
        const head = [item.title, item.company, item.period].filter(Boolean).join(" — ");
        if (head) lines.push(head);
        item.bullets.forEach((bullet) => lines.push(`- ${bullet}`));
      });
    }
    if (section.type === "formation") {
      section.items?.forEach((item) => {
        if (!isEducation(item)) return;
        lines.push([item.degree, item.school, item.year].filter(Boolean).join(" — "));
      });
    }
    if (section.type === "langues") {
      lines.push(
        section.items
          ?.map((item) => (typeof item === "string" ? item : ""))
          .filter(Boolean)
          .join(" • ") || ""
      );
    }
    lines.push("");
  });

  if (doc.ats_keywords.length) {
    lines.push(`Mots-clés ATS : ${doc.ats_keywords.join(", ")}`);
  }

  return lines.join("\n").replace(/\n{3,}/g, "\n\n").trim();
}

/** Version HTML autonome et imprimable. */
export function cvDocumentToHtml(doc: CVDocument): string {
  const body = cvDocumentToText(doc)
    .split("\n")
    .map((line) => {
      if (/^== .* ==$/.test(line)) {
        return `<h2>${escapeHtml(line.replace(/^== | ==$/g, ""))}</h2>`;
      }
      if (line.startsWith("- ")) {
        return `<p class="bullet">• ${escapeHtml(line.slice(2))}</p>`;
      }
      if (!line.trim()) return "<br />";
      return `<p>${escapeHtml(line)}</p>`;
    })
    .join("\n");

  return `<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8" />
<title>CV — ${escapeHtml(doc.full_name || "Prime Job")}</title>
<style>
  body { font-family: Georgia, "Times New Roman", serif; color: #111827; max-width: 820px; margin: 2rem auto; padding: 0 1.5rem; line-height: 1.5; }
  h1 { font-size: 1.9rem; margin-bottom: 0; }
  h2 { font-size: 0.95rem; text-transform: uppercase; letter-spacing: .08em; color: #4f46e5; border-bottom: 1px solid #e5e7eb; padding-bottom: .3rem; margin-top: 1.4rem; }
  p { margin: .25rem 0; font-size: .95rem; }
  .bullet { padding-left: 1rem; }
  @media print { body { margin: 0; } }
</style>
</head>
<body>
<h1>${escapeHtml(doc.full_name || "Prénom Nom")}</h1>
<p><strong>${escapeHtml(doc.headline)}</strong></p>
${body}
</body>
</html>`;
}
