import json
import logging
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings

logger = logging.getLogger("ai_engine.llm")

# Métadonnées de la dernière tentative LLM pour la requête courante (thread-safe).
# Permet aux moteurs (PrimeCV, PrimeMatch, PrimeInterview...) d'indiquer honnêtement
# si la réponse vient réellement de Gemini ou du moteur local de secours.
_local = threading.local()

DEFAULT_GEMINI_MODEL = "gemini-3.1-flash-lite"
GEMINI_FALLBACK_MODELS = [
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash-lite",
    "gemini-flash-lite-latest",
    "gemini-2.5-flash",
    "gemini-flash-latest",
]


def _set_meta(ai_source: str, ai_model: str | None = None, ai_error: str | None = None, latency_ms: int = 0):
    _local.meta = {
        "ai_source": ai_source,
        "ai_model": ai_model,
        "ai_error": ai_error,
        "latency_ms": latency_ms,
    }


def get_last_llm_meta() -> dict:
    meta = getattr(_local, "meta", None)
    if not isinstance(meta, dict):
        return {"ai_source": "local", "ai_model": None, "ai_error": None, "latency_ms": 0}
    return dict(meta)


def _extract_json(text: str) -> dict | None:
    """Extrait un objet JSON même si le modèle ajoute des balises ou du texte autour."""
    if not isinstance(text, str):
        return None
    cleaned = text.strip()
    cleaned = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        direct = json.loads(cleaned)
        if isinstance(direct, dict):
            return direct
    except (TypeError, ValueError):
        pass
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        value = json.loads(cleaned[start : end + 1])
    except (TypeError, ValueError):
        return None
    return value if isinstance(value, dict) else None


def _openai_json(api_key: str, model: str, system_prompt: str, user_prompt: str, max_tokens: int = 3072) -> dict | None:
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(
            {
                "model": model,
                "response_format": {"type": "json_object"},
                "temperature": 0.2,
                "max_tokens": max_tokens,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
        ).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        body = json.loads(resp.read().decode("utf-8"))
        content = body["choices"][0]["message"]["content"]
    return _extract_json(content)


class _GeminiModelUnavailable(Exception):
    """Le modèle n'existe pas, est retiré ou ne supporte pas ce format : essayer le suivant."""


class _GeminiAuthError(Exception):
    """Clé invalide ou accès refusé : inutile de multiplier les modèles."""


class _GeminiQuotaError(Exception):
    """Quota ou limitation de débit (429) sur ce modèle : basculer sur un modèle de secours."""


def _gemini_json(
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    max_tokens: int = 3072,
    timeout: int = 15,
) -> dict | None:
    clean_model = (model or DEFAULT_GEMINI_MODEL).strip()
    if clean_model.startswith("models/"):
        clean_model = clean_model[len("models/") :]

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{urllib.parse.quote(clean_model, safe='')}:generateContent"
        f"?key={urllib.parse.quote(api_key, safe='')}"
    )
    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": 0.3,
            # Budget généreux : les modèles Gemini 2.5/3 déduisent les jetons de
            # réflexion interne de maxOutputTokens. Avec 800 le JSON était tronqué.
            "maxOutputTokens": max(1024, min(8192, int(max_tokens or 3072))),
            "responseMimeType": "application/json",
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = ""
        try:
            raw = exc.read().decode("utf-8", errors="replace")
            parsed = json.loads(raw)
            detail = str((parsed.get("error") or {}).get("message", ""))[:180]
        except Exception:
            detail = ""
        # Ne jamais journaliser l'URL complète (elle contient ?key=...)
        low_detail = detail.lower()
        if (
            exc.code in (401, 403)
            or "api_key_invalid" in low_detail
            or "api key not valid" in low_detail
            or "api key expired" in low_detail
        ):
            raise _GeminiAuthError(f"HTTP {exc.code}: {detail or 'accès refusé'}") from None
        if exc.code == 429:
            raise _GeminiQuotaError(f"HTTP 429: {detail or 'quota/débit dépassé'}") from None
        if exc.code in (400, 404):
            raise _GeminiModelUnavailable(f"HTTP {exc.code}: {detail or 'modèle indisponible'}") from None
        raise _GeminiModelUnavailable(f"HTTP {exc.code}: {detail}") from None

    candidates = body.get("candidates") or []
    if not candidates:
        return None
    finish_reason = candidates[0].get("finishReason")
    parts = (candidates[0].get("content") or {}).get("parts") or []
    # Exclure les parties de réflexion interne (thought=True) : elles contiennent
    # du texte libre et des accolades qui corrompaient l'extraction JSON.
    text = "".join(
        str(part.get("text", ""))
        for part in parts
        if isinstance(part, dict) and part.get("text") and not part.get("thought")
    )
    if not text.strip():
        logger.info("Gemini %s: réponse vide (finishReason=%s)", clean_model, finish_reason)
        return None
    result = _extract_json(text)
    if result is None:
        logger.warning("Gemini %s: JSON non parsable (finishReason=%s, len=%s)", clean_model, finish_reason, len(text))
    return result


def _gemini_model_candidates() -> list[str]:
    configured = (getattr(settings, "AI_MODEL_NAME", "") or "").strip()
    ordered = [configured or DEFAULT_GEMINI_MODEL] + list(GEMINI_FALLBACK_MODELS)
    seen: set[str] = set()
    result: list[str] = []
    for m in ordered:
        if m and m not in seen:
            seen.add(m)
            result.append(m)
    # Limiter à 4 modèles distincts pour respecter le budget temps serverless.
    return result[:4]


def try_llm_json(system_prompt: str, user_prompt: str, max_tokens: int = 3072) -> dict | None:
    """
    Adaptateur vers un fournisseur LLM (OpenAI ou Gemini / Google AI Studio).

    Retourne None si AI_PROVIDER='local' ou si aucune clé n'est configurée,
    ce qui laisse les moteurs Prime Job répondre avec leur socle déterministe.
    Les erreurs sont désormais journalisées (sans fuite de clé) et exposées via
    get_last_llm_meta() pour le diagnostic admin.
    """
    provider = (getattr(settings, "AI_PROVIDER", "local") or "local").lower()
    api_key = (getattr(settings, "AI_PROVIDER_API_KEY", "") or "").strip()
    if not api_key and provider == "gemini":
        api_key = (getattr(settings, "GEMINI_API_KEY", "") or "").strip()
    if provider == "local" or not api_key:
        _set_meta("local", ai_error="not_configured" if provider != "local" else "local_provider")
        return None

    t0 = time.monotonic()

    if provider == "gemini":
        models = _gemini_model_candidates()
        last_error: str | None = None
        for idx, model in enumerate(models):
            # Budget global pour rester confortablement dans le timeout serverless.
            elapsed = time.monotonic() - t0
            if elapsed > 18 and idx > 0:
                break
            timeout = max(5, min(14, int(19 - elapsed)))
            try:
                result = _gemini_json(api_key, model, system_prompt, user_prompt, max_tokens=max_tokens, timeout=timeout)
            except _GeminiAuthError as exc:
                last_error = str(exc)
                logger.error("Gemini authentification échouée (vérifiez AI_PROVIDER_API_KEY): %s", last_error)
                break
            except _GeminiQuotaError as exc:
                last_error = str(exc)
                logger.warning("Gemini quota sur %s -> bascule sur un modèle de secours (%s)", model, last_error)
                continue
            except _GeminiModelUnavailable as exc:
                last_error = str(exc)
                logger.warning("Gemini modèle %s indisponible -> modèle suivant (%s)", model, last_error)
                continue
            except Exception as exc:
                last_error = f"{type(exc).__name__}: {str(exc)[:140]}"
                logger.warning("Gemini erreur réseau sur %s (%s)", model, last_error)
                continue

            if isinstance(result, dict) and result:
                ms = int((time.monotonic() - t0) * 1000)
                _set_meta("gemini", ai_model=model, ai_error=None, latency_ms=ms)
                return result
            last_error = last_error or f"Réponse vide/non JSON du modèle {model}"
            # Si le modèle a répondu 200 mais tronqué, passer au modèle suivant.

        ms = int((time.monotonic() - t0) * 1000)
        _set_meta("local", ai_error=last_error or "no_valid_response", latency_ms=ms)
        return None

    if provider == "openai":
        model = getattr(settings, "AI_MODEL_NAME", "") or "gpt-4o-mini"
        for _ in range(2):
            try:
                result = _openai_json(api_key, model, system_prompt, user_prompt, max_tokens=max_tokens)
                if result is not None:
                    _set_meta("openai", ai_model=model, latency_ms=int((time.monotonic() - t0) * 1000))
                    return result
            except Exception as exc:
                _set_meta("local", ai_error=f"{type(exc).__name__}: {str(exc)[:120]}")
                logger.warning("OpenAI erreur (%s)", type(exc).__name__)
                continue
        _set_meta("local", ai_error="openai_invalid_response", latency_ms=int((time.monotonic() - t0) * 1000))
        return None

    _set_meta("local", ai_error=f"unsupported_provider:{provider}")
    return None
