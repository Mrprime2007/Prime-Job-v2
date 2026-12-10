import { apiFetch } from "@/lib/api";

export interface GeoDetectionResult {
  city: string;
  country: string;
  latitude: number;
  longitude: number;
  source: string;
  nearest_hubs?: Array<{ city: string; distance_km: number }>;
}

export function haversineKm(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const R = 6371;
  const dLat = ((lat2 - lat1) * Math.PI) / 180;
  const dLon = ((lon2 - lon1) * Math.PI) / 180;
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos((lat1 * Math.PI) / 180) *
      Math.cos((lat2 * Math.PI) / 180) *
      Math.sin(dLon / 2) ** 2;
  return Math.round(2 * R * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a)) * 10) / 10;
}

export function detectUserLocation(): Promise<GeoDetectionResult> {
  return new Promise((resolve, reject) => {
    if (typeof window === "undefined" || !("geolocation" in navigator)) {
      reject(new Error("La géolocalisation n'est pas supportée par votre navigateur."));
      return;
    }

    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        const { latitude, longitude } = pos.coords;
        try {
          const data = await apiFetch<GeoDetectionResult>(
            `/ai/reverse-geocode/?lat=${latitude}&lon=${longitude}`
          );
          resolve(data);
        } catch {
          resolve({
            city: "Yaoundé",
            country: "Cameroun",
            latitude,
            longitude,
            source: "browser_gps",
          });
        }
      },
      (err) => {
        reject(new Error(err.message || "Permission de géolocalisation refusée."));
      },
      { enableHighAccuracy: false, timeout: 8000 }
    );
  });
}
