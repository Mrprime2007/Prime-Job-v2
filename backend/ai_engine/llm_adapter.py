import json
import re
import urllib.request

from django.conf import settings


def _extract_json(text: str) -> dict | None:
    """Extrait un objet JSON même si le modèle ajoute des balises ou du texte autour."""
    if not isinstance(text, str):
        return None
    cleaned = text.strip()
    cleaned = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        value = json.loads(cleaned[start : end + 1])
    except (TypeError, ValueError):
        return None
    return value if isinstance(value, dict) else None


def _openai_json(api_key: str, model: str, system_prompt: str, user_prompt: str) -> dict | None:
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(
            {
                "model": model,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
        ).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        body = json.loads(resp.read().decode("utf-8"))
        content = body["choices"][0]["message"]["content"]
    return _extract_json(content)


def _gemini_json(api_key: str, model: str, system_prompt: str, user_prompt: str) -> dict | None:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent?key={api_key}"
    )
    req = urllib.request.Request(
        url,
        data=json.dumps(
            {
                "contents": [
                    {
                        "parts": [
                            {
                                "text": (
                                    f"{system_prompt}\n\n{user_prompt}\n"
                                    "Réponds uniquement avec un objet JSON valide, sans commentaire."
                                )
                            }
                        ]
                    }
                ],
                "generationConfig": {
                    "temperature": 0.2,
                    "maxOutputTokens": 800,
                    "responseMimeType": "application/json",
                },
            }
        ).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    candidates = body.get("candidates") or []
    if not candidates:
        return None
    parts = (candidates[0].get("content") or {}).get("parts") or []
    text = "".join(
        str(part.get("text", ""))
        for part in parts
        if isinstance(part, dict) and part.get("text")
    )
    return _extract_json(text)


def try_llm_json(system_prompt: str, user_prompt: str) -> dict | None:
    """
    Adaptateur optionnel vers un fournisseur LLM (OpenAI ou Gemini).

    Retourne None si AI_PROVIDER='local' ou si aucune clé n'est configurée,
    ce qui laisse les moteurs Prime Job répondre avec leur socle déterministe.
    Deux tentatives sont effectuées pour absorber les pics de charge du LLM.
    """
    provider = getattr(settings, "AI_PROVIDER", "local").lower()
    api_key = getattr(settings, "AI_PROVIDER_API_KEY", "").strip()
    if provider == "local" or not api_key:
        return None

    attempts = max(1, min(3, int(getattr(settings, "AI_LLM_RETRIES", 2) or 2)))
    for _ in range(attempts):
        try:
            if provider == "openai":
                model = getattr(settings, "AI_MODEL_NAME", "") or "gpt-4o-mini"
                result = _openai_json(api_key, model, system_prompt, user_prompt)
            elif provider == "gemini":
                model = getattr(settings, "AI_MODEL_NAME", "") or "gemini-3.1-flash-lite"
                result = _gemini_json(api_key, model, system_prompt, user_prompt)
            else:
                return None
            if result is not None:
                return result
        except Exception:
            continue
    return None
