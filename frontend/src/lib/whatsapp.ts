/**
 * Utilitaires WhatsApp : normalisation des numéros et construction de liens
 * cliquables (wa.me) réutilisés dans la messagerie et les profils.
 */

const DEFAULT_COUNTRY_CODE = "237"; // Cameroun

export function normalizeWhatsAppPhone(raw: string | null | undefined): string {
  let digits = (raw || "").replace(/[^\d]/g, "");
  if (!digits) return "";
  if (digits.startsWith("00")) {
    digits = digits.slice(2);
  }
  // Un numéro local camerounais comporte 9 chiffres (6XX XX XX XX).
  if (digits.length === 9) {
    digits = `${DEFAULT_COUNTRY_CODE}${digits}`;
  }
  return digits;
}

export function whatsappHref(
  raw: string | null | undefined,
  message?: string
): string {
  const phone = normalizeWhatsAppPhone(raw);
  if (!phone) return "";
  const base = `https://wa.me/${phone}`;
  return message ? `${base}?text=${encodeURIComponent(message)}` : base;
}

export function formatPhoneDisplay(raw: string | null | undefined): string {
  const value = (raw || "").trim();
  return value || "Numéro non renseigné";
}
