"use client";

import { useState } from "react";
import { LocateFixed, MapPin, ExternalLink } from "lucide-react";

type LocationValue = {
  city?: string;
  latitude?: number | null;
  longitude?: number | null;
};

type Props = {
  city?: string;
  latitude?: number | null;
  longitude?: number | null;
  onChange: (next: LocationValue) => void;
  label?: string;
};

/**
 * Géolocalisation opérationnelle sans clé API:
 * - Position appareil via navigator.geolocation (navigateur / WebView Android)
 * - Géocodage inverse ville/adresse via OpenStreetMap Nominatim (sans clé)
 * - Aperçu carte via OpenStreetMap embed (sans clé)
 */
export function LocationPicker({ city, latitude, longitude, onChange, label = "Localisation" }: Props) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [address, setAddress] = useState<string | null>(null);

  const hasCoords = typeof latitude === "number" && typeof longitude === "number";

  const reverseGeocode = async (lat: number, lon: number) => {
    const url = `https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${encodeURIComponent(lat)}&lon=${encodeURIComponent(lon)}`;
    const res = await fetch(url, { headers: { Accept: "application/json" } });
    if (!res.ok) throw new Error("Géocodage indisponible.");
    const data = await res.json();
    const a = data.address || {};
    const detectedCity =
      a.city || a.town || a.village || a.municipality || a.hamlet || a.state || "";
    const display = data.display_name || detectedCity || "Position détectée";
    return { detectedCity, display };
  };

  const locate = () => {
    setError(null);
    if (typeof window === "undefined" || !("geolocation" in navigator)) {
      setError("La géolocalisation n'est pas disponible sur cet appareil.");
      return;
    }
    setLoading(true);
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        const lat = Number(pos.coords.latitude.toFixed(6));
        const lon = Number(pos.coords.longitude.toFixed(6));
        try {
          const { detectedCity, display } = await reverseGeocode(lat, lon);
          setAddress(display);
          onChange({
            city: detectedCity || city || "",
            latitude: lat,
            longitude: lon,
          });
        } catch {
          // La position est quand même utilisable même si le géocodage échoue.
          setAddress(null);
          onChange({ city: city || "", latitude: lat, longitude: lon });
        } finally {
          setLoading(false);
        }
      },
      (err) => {
        setLoading(false);
        if (err.code === err.PERMISSION_DENIED) {
          setError("Permission de localisation refusée. Autorisez la localisation puis réessayez.");
        } else if (err.code === err.TIMEOUT) {
          setError("Délai dépassé lors de la localisation. Réessayez.");
        } else {
          setError("Impossible d'obtenir votre position.");
        }
      },
      { enableHighAccuracy: true, timeout: 12000, maximumAge: 300000 }
    );
  };

  const mapSrc = hasCoords
    ? `https://www.openstreetmap.org/export/embed.html?bbox=${longitude! - 0.02}%2C${latitude! - 0.02}%2C${longitude! + 0.02}%2C${latitude! + 0.02}&layer=mapnik&marker=${latitude}%2C${longitude}`
    : null;
  const mapLink = hasCoords
    ? `https://www.openstreetmap.org/?mlat=${latitude}&mlon=${longitude}#map=14/${latitude}/${longitude}`
    : null;
  const googleMapsLink = hasCoords
    ? `https://www.google.com/maps/search/?api=1&query=${latitude},${longitude}`
    : city
      ? `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(city)}`
      : "https://www.google.com/maps";

  return (
    <div className="geo-picker">
      <div style={{ display: "flex", justifyContent: "space-between", gap: "0.75rem", alignItems: "center", flexWrap: "wrap" }}>
        <label className="label" style={{ marginBottom: 0 }}>{label}</label>
        <button type="button" className="btn btn-secondary btn-sm" onClick={locate} disabled={loading}>
          <LocateFixed size={14} />
          {loading ? "Localisation..." : "Utiliser ma position"}
        </button>
      </div>
      <p className="field-hint" style={{ marginTop: "0.35rem" }}>
        Position appareil + carte OpenStreetMap (sans clé API). Vous pouvez aussi saisir la ville manuellement.
      </p>
      {error && <p style={{ color: "var(--danger)", fontSize: "0.84rem", marginTop: "0.35rem" }}>{error}</p>}
      {hasCoords && (
        <div style={{ marginTop: "0.6rem", display: "flex", flexDirection: "column", gap: "0.45rem" }}>
          <div style={{ fontSize: "0.84rem", color: "var(--text-muted)", display: "flex", gap: "0.5rem", alignItems: "center", flexWrap: "wrap" }}>
            <MapPin size={14} />
            <span>Lat {latitude} · Lon {longitude}{address ? ` · ${address}` : ""}</span>
            {mapLink && (
              <a href={mapLink} target="_blank" rel="noreferrer" style={{ color: "var(--primary)", display: "inline-flex", alignItems: "center", gap: "0.2rem" }}>
                Ouvrir OpenStreetMap <ExternalLink size={12} />
              </a>
            )}
            <a href={googleMapsLink} target="_blank" rel="noreferrer" style={{ color: "var(--primary)", display: "inline-flex", alignItems: "center", gap: "0.2rem" }}>
              Préciser sur Google Maps <ExternalLink size={12} />
            </a>
          </div>
          <div style={{ borderRadius: "12px", overflow: "hidden", border: "1px solid var(--border)" }}>
            <iframe
              title="Carte OpenStreetMap"
              src={mapSrc!}
              style={{ width: "100%", height: "220px", border: 0, display: "block" }}
              loading="lazy"
            />
          </div>
        </div>
      )}
    </div>
  );
}
