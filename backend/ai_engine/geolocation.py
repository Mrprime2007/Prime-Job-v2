import json
import math
import urllib.parse
import urllib.request

CITY_COORDINATES = {
    "yaounde": (3.8480, 11.5021, "Yaoundé", "Cameroun"),
    "douala": (4.0511, 9.7679, "Douala", "Cameroun"),
    "buea": (4.1527, 9.2410, "Buea", "Cameroun"),
    "bamenda": (5.9631, 10.1591, "Bamenda", "Cameroun"),
    "bafoussam": (5.4778, 10.4176, "Bafoussam", "Cameroun"),
    "garoua": (9.3014, 13.3977, "Garoua", "Cameroun"),
    "maroua": (10.5910, 14.3159, "Maroua", "Cameroun"),
    "kribi": (2.9373, 9.9077, "Kribi", "Cameroun"),
    "ngaoundere": (7.3167, 13.5833, "Ngaoundéré", "Cameroun"),
    "limbe": (4.0167, 9.2167, "Limbé", "Cameroun"),
    "dakar": (14.7167, -17.4677, "Dakar", "Sénégal"),
    "abidjan": (5.3599, -4.0083, "Abidjan", "Côte d'Ivoire"),
    "libreville": (0.4162, 9.4673, "Libreville", "Gabon"),
    "kinshasa": (-4.4419, 15.2663, "Kinshasa", "RDC"),
    "lome": (6.1375, 1.2123, "Lomé", "Togo"),
    "cotonou": (6.3703, 2.3912, "Cotonou", "Bénin"),
    "paris": (48.8566, 2.3522, "Paris", "France"),
}


def _normalize_city(name: str) -> str:
    import unicodedata

    raw = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode("ascii")
    return raw.strip().lower()


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calcule la distance orthodromique en kilomètres entre deux points GPS."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 1)


def geocode_city(query: str) -> dict:
    """
    Géocode une ville ou adresse gratuitement via le référentiel local
    puis OpenStreetMap Nominatim (API gratuite sans clé).
    """
    key = _normalize_city(query)
    if key in CITY_COORDINATES:
        lat, lon, city, country = CITY_COORDINATES[key]
        return {
            "query": query,
            "city": city,
            "country": country,
            "latitude": lat,
            "longitude": lon,
            "source": "local_reference",
        }

    try:
        encoded = urllib.parse.urlencode({"q": query, "format": "json", "limit": 1, "addressdetails": 1})
        req = urllib.request.Request(
            f"https://nominatim.openstreetmap.org/search?{encoded}",
            headers={"User-Agent": "PrimeJobV2/2.0 (contact@primejob.cm)"},
        )
        with urllib.request.urlopen(req, timeout=6) as resp:
            items = json.loads(resp.read().decode("utf-8"))
            if items:
                item = items[0]
                addr = item.get("address", {})
                return {
                    "query": query,
                    "city": addr.get("city") or addr.get("town") or addr.get("state") or query,
                    "country": addr.get("country", ""),
                    "latitude": float(item["lat"]),
                    "longitude": float(item["lon"]),
                    "display_name": item.get("display_name", query),
                    "source": "openstreetmap_nominatim",
                }
    except Exception:
        pass

    return {
        "query": query,
        "city": query,
        "country": "Cameroun",
        "latitude": 3.8480,
        "longitude": 11.5021,
        "source": "fallback",
    }


def reverse_geocode(lat: float, lon: float) -> dict:
    """Identifie la ville la plus proche à partir de coordonnées GPS (Nominatim + fallback local)."""
    try:
        encoded = urllib.parse.urlencode({"lat": lat, "lon": lon, "format": "json", "addressdetails": 1})
        req = urllib.request.Request(
            f"https://nominatim.openstreetmap.org/reverse?{encoded}",
            headers={"User-Agent": "PrimeJobV2/2.0 (contact@primejob.cm)"},
        )
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            addr = data.get("address", {})
            city = addr.get("city") or addr.get("town") or addr.get("village") or addr.get("state") or "Yaoundé"
            return {
                "city": city,
                "country": addr.get("country", "Cameroun"),
                "latitude": lat,
                "longitude": lon,
                "display_name": data.get("display_name", city),
                "source": "openstreetmap_nominatim",
            }
    except Exception:
        # Fallback sur la ville de référence la plus proche
        nearest_city = "Yaoundé"
        nearest_country = "Cameroun"
        best_dist = float("inf")
        for c_lat, c_lon, city_name, country_name in CITY_COORDINATES.values():
            d = haversine_km(lat, lon, c_lat, c_lon)
            if d < best_dist:
                best_dist = d
                nearest_city = city_name
                nearest_country = country_name
        return {
            "city": nearest_city,
            "country": nearest_country,
            "latitude": lat,
            "longitude": lon,
            "distance_to_center_km": best_dist,
            "source": "local_nearest",
        }
