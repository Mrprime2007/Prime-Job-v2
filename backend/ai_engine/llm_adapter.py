import json
import urllib.request
from django.conf import settings


def try_llm_json(system_prompt: str, user_prompt: str) -> dict | None:
    """
    Adaptateur optionnel vers un fournisseur LLM (OpenAI ou Gemini).
    Retourne None si AI_PROVIDER='local' ou si aucune clé n'est configurée,
    permettant un fallback déterministe fiable à 100%.
    """
    provider = getattr(settings, "AI_PROVIDER", "local").lower()
    api_key = getattr(settings, "AI_PROVIDER_API_KEY", "").strip()
    if provider == "local" or not api_key:
        return None

    try:
        if provider == "openai":
            model = getattr(settings, "AI_MODEL_NAME", "") or "gpt-4o-mini"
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
            with urllib.request.urlopen(req, timeout=12) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                return json.loads(body["choices"][0]["message"]["content"])

        if provider == "gemini":
            model = getattr(settings, "AI_MODEL_NAME", "") or "gemini-2.0-flash"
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
                                    {"text": f"{system_prompt}\n\n{user_prompt}\nRéponds uniquement en JSON valide."}
                                ]
                            }
                        ]
                    }
                ).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                raw_text = body["candidates"][0]["content"]["parts"][0]["text"]
                cleaned = raw_text.strip().removeprefix("```json").removesuffix("```").strip()
                return json.loads(cleaned)
    except Exception:
        return None

    return None
