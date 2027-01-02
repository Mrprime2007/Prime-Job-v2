"use client";

import { useState } from "react";
import { Globe2, LocateFixed, MapPin, ExternalLink } from "lucide-react";
import { apiFetch } from "@/lib/api";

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

type ReverseGeocodeResponse = {
  city?: string;
  country?: string;
  display_name?: string;
  formatted_address?: string;
  source?: string;
};

type NetworkGeolocateResponse = {
  latitude?: number | null;
  longitude?: number | null;
  city?: string;
  accuracy_m?: number | null;
  source?: string;
  precision?: string;
  detail?: string;
};

/**
 * Géolocalisation passant par le backend Prime Job (/api/v1/ai/) :
 * - Position GPS de l'appareil (navigateur / WebView Android) + géocodage inverse
 *   Google Maps Geocoding API côté serveur (repli OpenStreetMap/référentiel local)
 * - Secours automatique via la géolocalisation réseau (Google Geolocation API / IP)
 *   si le GPS est refusé, indisponible ou trop lent
 * - Géocodage de la ville saisie (/ai/geocode/) sans quitter la page
 * La clé Google Maps reste strictement côté serveur.
 */
export function LocationPicker({ city, latitude, longitude, onChange, label = "Localisation" }: Props) {
  const [loading, setLoading] = useState(false);
  const [cityLoading, setCityLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [address, setAddress] = useState<string | null>(null);
  const [sourceLabel, setSourceLabel] = useState<string | null>(null);

  const hasCoords = typeof latitude === "number" && typeof longitude === "number";

  const sourceToLabel = (source?: string) => {
    switch (source) {
      case "google_maps":
        return "Google Maps";
      case "google_geolocation_api":
        return "Google Geolocation";
      case "openstreetmap_nominatim":
        return "OpenStreetMap";
      case "ip_approximation":
        return "Position réseau approximative";
      default:
        return null;
    }
  };

  const reverseGeocode = async (lat: number, lon: number) => {
    try {
      const data = await apiFetch<ReverseGeocodeResponse>(
        `/ai/reverse-geocode/?lat=${encodeURIComponent(lat)}&lon=${encodeURIComponent(lon)}`
      );
      const detectedCity = data.city || city || "";
      const display = data.formatted_address || data.display_name || detectedCity || "Position détectée";
      return { detectedCity, display, source: data.source };
    } catch {
      // Secours direct navigateur si l'endpoint backend ne répond pas
      const url = `https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${encodeURIComponent(lat)}&lon=${encodeURIComponent(lon)}`;
      const res = await fetch(url, { headers: { Accept: "application/json" } });
      if (!res.ok) throw new Error("Géocodage indisponible.");
      const data = await res.json();
      const a = data.address || {};
      const detectedCity = a.city || a.town || a.village || a.municipality || a.hamlet || a.state || "";
      return {
        detectedCity,
        display: data.display_name || detectedCity || "Position détectée",
        source: "openstreetmap_nominatim",
      };
    }
  };

  const locateByNetwork = async (): Promise<boolean> => {
    // Important : l'approximation IP doit partir du navigateur de l'utilisateur,
    // jamais du serveur Vercel (dont l'IP publique est dans un datacenter US).
    try {
      const res = await fetch("https://ipwho.is/", { headers: { Accept: "application/json" } });
      if (res.ok) {
        const ipData = await res.json();
        if (ipData && ipData.success !== false && ipData.latitude != null && ipData.longitude != null) {
          const lat = Number(Number(ipData.latitude).toFixed(6));
          const lon = Number(Number(ipData.longitude).toFixed(6));
          let detectedCity = ipData.city || "";
          try {
            const rev = await reverseGeocode(lat, lon);
            detectedCity = rev.detectedCity || detectedCity;
          } catch {
            // La ville renvoyée par ipwho.is suffit
          }
          setAddress(null);
          onChange({ city: detectedCity || city || "", latitude: lat, longitude: lon });
          setSourceLabel("Position réseau approximative");
          setNotice(
            "Position approximative obtenue via votre réseau (IP publique). Pour un point précis, autorisez le GPS ou précisez sur Google Maps."
          );
          return true;
        }
      }
    } catch {
      // Passer au secours serveur ci-dessous
    }

    try {
      const data = await apiFetch<NetworkGeolocateResponse>("/ai/geolocate/");
      if (typeof data.latitude === "number" && typeof data.longitude === "number") {
        const lat = data.latitude;
        const lon = data.longitude;
        setAddress(null);
        onChange({
          city: data.city || city || "",
          latitude: lat,
          longitude: lon,
        });
        setSourceLabel(sourceToLabel(data.source));
        setNotice(
          "Position approximative obtenue par le réseau. Pour un point précis au mètre près, autorisez le GPS ou utilisez « Préciser sur Google Maps »."
        );
        return true;
      }
    } catch {
      // Repli échoué : on laisse le message d'erreur initial
    }
    return false;
  };

  const locate = () => {
    setError(null);
    setNotice(null);
    if (typeof window === "undefined" || !("geolocation" in navigator)) {
      setLoading(true);
      locateByNetwork().then((ok) => {
        setLoading(false);
        if (!ok) setError("La géolocalisation n'est pas disponible sur cet appareil et la position réseau a échoué.");
      });
      return;
    }
    setLoading(true);
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        const lat = Number(pos.coords.latitude.toFixed(6));
        const lon = Number(pos.coords.longitude.toFixed(6));
        try {
          const { detectedCity, display, source } = await reverseGeocode(lat, lon);
          setAddress(display);
          setSourceLabel(sourceToLabel(source));
          onChange({
            city: detectedCity || city || "",
            latitude: lat,
            longitude: lon,
          });
        } catch {
          setAddress(null);
          setSourceLabel(null);
          onChange({ city: city || "", latitude: lat, longitude: lon });
        } finally {
          setLoading(false);
        }
      },
      async (err) => {
        // GPS refusé / expiré / indisponible (souvent en WebView Android) : essayer la géolocalisation réseau
        const ok = await locateByNetwork();
        setLoading(false);
        if (!ok) {
          if (err.code === err.PERMISSION_DENIED) {
            setError("Permission de localisation refusée. Autorisez la localisation dans votre navigateur, ou saisissez votre ville ci-dessous.");
          } else if (err.code === err.TIMEOUT) {
            setError("Délai dépassé lors de la localisation GPS. Réessayez ou saisissez votre ville.");
          } else {
            setError("Impossible d'obtenir votre position GPS. Saisissez votre ville ou réessayez.");
          }
        }
      },
      { enableHighAccuracy: true, timeout: 12000, maximumAge: 300000 }
    );
  };

  const locateCity = async () => {
    const query = (city || "").trim();
    if (!query) {
      setError("Saisissez d'abord un nom de ville ou de quartier.");
      return;
    }
    setCityLoading(true);
    setError(null);
    setNotice(null);
    try {
      const data = await apiFetch<{
        city?: string;
        latitude?: number;
        longitude?: number;
        display_name?: string;
        source?: string;
      }>(`/ai/geocode/?q=${encodeURIComponent(query)}`);
      if (typeof data.latitude === "number" && typeof data.longitude === "number") {
        onChange({
          city: data.city || query,
          latitude: Number(data.latitude.toFixed(6)),
          longitude: Number(data.longitude.toFixed(6)),
        });
        setAddress(data.display_name || null);
        setSourceLabel(sourceToLabel(data.source));
        setNotice(`Ville « ${query} » géolocalisée avec succès.`);
      } else {
        setError("Impossible de géocoder cette ville. Essayez un nom plus précis (ex. « Bonapriso, Douala »).");
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Géocodage de la ville indisponible.");
    } finally {
      setCityLoading(false);
    }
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
      <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem", alignItems: "center", flexWrap: "wrap" }}>
        <label className="label" style={{ marginBottom: 0 }}>{label}</label>
        <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
          <button type="button" className="btn btn-secondary btn-sm" onClick={locate} disabled={loading || cityLoading}>
            <LocateFixed size={14} />
            {loading ? "Localisation..." : "Ma position GPS"}
          </button>
          <button type="button" className="btn btn-secondary btn-sm" onClick={locateCity} disabled={loading || cityLoading} title="Géocoder la ville saisie">
            <Globe2 size={14} />
            {cityLoading ? "Recherche..." : "Géocoder la ville"}
          </button>
        </div>
      </div>
      <p className="field-hint" style={{ marginTop: "0.35rem" }}>
        Position GPS + Google Maps (géocodage serveur sécurisé). Si le GPS est refusé, Prime Job tente automatiquement la position réseau.
      </p>
      {error && <p style={{ color: "var(--danger)", fontSize: "0.84rem", marginTop: "0.35rem" }}>{error}</p>}
      {notice && <p style={{ color: "var(--primary)", fontSize: "0.8rem", marginTop: "0.35rem" }}>{notice}</p>}
      {hasCoords && (
        <div style={{ marginTop: "0.6rem", display: "flex", flexDirection: "column", gap: "0.45rem" }}>
          <div style={{ fontSize: "0.84rem", color: "var(--text-muted)", display: "flex", gap: "0.5rem", alignItems: "center", flexWrap: "wrap" }}>
            <MapPin size={14} />
            <span>
              Lat {latitude} · Lon {longitude}
              {address ? ` · ${address}` : ""}
            </span>
            {sourceLabel && <span className="badge">{sourceLabel}</span>}
            {mapLink && (
              <a href={mapLink} target="_blank" rel="noreferrer" style={{ color: "var(--primary)", display: "inline-flex", alignItems: "center", gap: "0.2rem" }}>
                OpenStreetMap <ExternalLink size={12} />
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
