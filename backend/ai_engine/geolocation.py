import json
import logging
import math
import urllib.parse
import urllib.request

from django.conf import settings

logger = logging.getLogger("ai_engine.geolocation")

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


def _google_maps_key() -> str:
    return (getattr(settings, "GOOGLE_MAPS_API_KEY", "") or "").strip()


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


def _extract_google_city(components: list, fallback: str = "") -> str:
    wanted = (
        "locality",
        "sublocality_level_1",
        "administrative_area_level_3",
        "administrative_area_level_2",
        "administrative_area_level_1",
    )
    by_type = {}
    for comp in components or []:
        for t in comp.get("types", []):
            by_type.setdefault(t, comp.get("long_name", ""))
    for t in wanted:
        if by_type.get(t):
            return by_type[t]
    return fallback


def _google_result_to_dict(query: str, item: dict) -> dict | None:
    location = ((item.get("geometry") or {}).get("location") or {})
    lat, lon = location.get("lat"), location.get("lng")
    if lat is None or lon is None:
        return None
    components = item.get("address_components") or []
    city = _extract_google_city(components, query)
    country = ""
    for comp in components:
        if "country" in (comp.get("types") or []):
            country = comp.get("long_name", "")
            break
    return {
        "query": query,
        "city": city,
        "country": country or "Cameroun",
        "latitude": round(float(lat), 6),
        "longitude": round(float(lon), 6),
        "display_name": item.get("formatted_address", query),
        "formatted_address": item.get("formatted_address", query),
        "source": "google_maps",
    }


def _google_geocode(query: str) -> dict | None:
    key = _google_maps_key()
    if not key:
        return None
    params = urllib.parse.urlencode(
        {
            "address": query,
            "language": "fr",
            "region": "cm",
            "key": key,
        }
    )
    url = f"https://maps.googleapis.com/maps/api/geocode/json?{params}"
    try:
        with urllib.request.urlopen(url, timeout=6) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        status_str = data.get("status")
        if status_str == "OK" and data.get("results"):
            return _google_result_to_dict(query, data["results"][0])
        if status_str not in ("ZERO_RESULTS", None):
            logger.warning("Google Geocoding status=%s (%s)", status_str, str(data.get("error_message", ""))[:120])
    except Exception as exc:
        logger.warning("Google Geocoding erreur réseau: %s", type(exc).__name__)
    return None


def _google_reverse_geocode(lat: float, lon: float) -> dict | None:
    key = _google_maps_key()
    if not key:
        return None
    params = urllib.parse.urlencode({"latlng": f"{lat},{lon}", "language": "fr", "key": key})
    url = f"https://maps.googleapis.com/maps/api/geocode/json?{params}"
    try:
        with urllib.request.urlopen(url, timeout=6) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if data.get("status") == "OK" and data.get("results"):
            parsed = _google_result_to_dict("", data["results"][0])
            if parsed:
                parsed["latitude"] = lat
                parsed["longitude"] = lon
                return parsed
    except Exception as exc:
        logger.warning("Google Reverse Geocoding erreur réseau: %s", type(exc).__name__)
    return None


def network_geolocate() -> dict:
    """Géolocalisation réseau (IP / points d'accès Wi-Fi / antennes) via Google Geolocation API.

    Utile quand le GPS navigateur est refusé, indisponible (WebView) ou imprécis.
    Repli automatique sur une estimation IP Nominatim/locale si la clé n'est pas configurée.
    """
    key = _google_maps_key()
    if key:
        try:
            req = urllib.request.Request(
                f"https://www.googleapis.com/geolocation/v1/geolocate?key={urllib.parse.quote(key, safe='')}",
                data=b"{}",
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=7) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            loc = data.get("location") or {}
            if "lat" in loc and "lng" in loc:
                lat, lon = round(float(loc["lat"]), 6), round(float(loc["lng"]), 6)
                info = reverse_geocode(lat, lon)
                info.update(
                    {
                        "latitude": lat,
                        "longitude": lon,
                        "accuracy_m": data.get("accuracy"),
                        "source": "google_geolocation_api",
                        "precision": "approximative_reseau",
                    }
                )
                return info
        except urllib.error.HTTPError as exc:
            logger.warning("Google Geolocation API HTTP %s", exc.code)
        except Exception as exc:
            logger.warning("Google Geolocation API erreur: %s", type(exc).__name__)

    # Repli sans clé : position publique approchée via ipwho.is (HTTPS, sans clé)
    try:
        req = urllib.request.Request("https://ipwho.is/", headers={"User-Agent": "PrimeJobV2/2.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if data.get("success") and data.get("latitude") is not None:
            lat, lon = round(float(data["latitude"]), 5), round(float(data["longitude"]), 5)
            info = reverse_geocode(lat, lon)
            info.update(
                {
                    "latitude": lat,
                    "longitude": lon,
                    "accuracy_m": 15000,
                    "source": "ip_approximation",
                    "precision": "approximative_ip",
                }
            )
            return info
    except Exception as exc:
        logger.info("Géolocalisation IP de secours indisponible: %s", type(exc).__name__)

    return {
        "latitude": None,
        "longitude": None,
        "city": "",
        "country": "",
        "source": "unavailable",
        "detail": "Localisation réseau indisponible. Autorisez la localisation de l'appareil ou saisissez votre ville.",
    }


def geocode_city(query: str) -> dict:
    """
    Géocode une ville, un quartier ou une adresse précise.
    Ordre de précision : Google Maps Geocoding API (si clé configurée) -> référentiel
    local des grandes villes -> OpenStreetMap Nominatim -> repli local.
    """
    query = (query or "").strip()
    key = _normalize_city(query)
    google_res = _google_geocode(query)
    if google_res:
        return google_res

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
    """Identifie la ville/adresse à partir de coordonnées GPS (Google Maps puis Nominatim puis ville proche)."""
    google_res = _google_reverse_geocode(lat, lon)
    if google_res:
        return google_res

    try:
        encoded = urllib.parse.urlencode({"lat": lat, "lon": lon, "format": "json", "addressdetails": 1})
        req = urllib.request.Request(
            f"https://nominatim.openstreetmap.org/reverse?{encoded}",
            headers={"User-Agent": "PrimeJobV2/2.0 (contact@primejob.cm)"},
        )
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            addr = data.get("address", {})
            city = addr.get("city") or addr.get("town") or addr.get("village") or addr.get("municipality") or addr.get("state") or "Yaoundé"
            return {
                "city": city,
                "country": addr.get("country", "Cameroun"),
                "latitude": lat,
                "longitude": lon,
                "display_name": data.get("display_name", city),
                "formatted_address": data.get("display_name", city),
                "source": "openstreetmap_nominatim",
            }
    except Exception:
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
