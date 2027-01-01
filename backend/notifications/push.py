import json
import logging
from typing import Any

from django.conf import settings

logger = logging.getLogger(__name__)

_firebase_app = None
_firebase_init_attempted = False


def _load_service_account() -> dict | None:
    """Charge les credentials Firebase depuis les variables d'environnement.

    Priorité:
    - FIREBASE_SERVICE_ACCOUNT_JSON: JSON brut (ou base64 décodé côté plateforme)
    - FIREBASE_SERVICE_ACCOUNT_FILE: chemin local (dev)
    """
    raw = (getattr(settings, "FIREBASE_SERVICE_ACCOUNT_JSON", "") or "").strip()
    if raw:
        try:
            data = json.loads(raw)
            if isinstance(data, dict):
                return data
        except Exception:
            # Supporte le cas où le JSON a été échappé/encodé en string.
            try:
                data = json.loads(raw.encode("utf-8").decode("unicode_escape"))
                if isinstance(data, dict):
                    return data
            except Exception:
                logger.exception("FIREBASE_SERVICE_ACCOUNT_JSON invalide (JSON)." )
                return None

    path = (getattr(settings, "FIREBASE_SERVICE_ACCOUNT_FILE", "") or "").strip()
    if path:
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
        except Exception:
            logger.exception("Impossible de lire FIREBASE_SERVICE_ACCOUNT_FILE.")
    return None


def _get_firebase_app():
    global _firebase_app, _firebase_init_attempted
    if _firebase_app is not None:
        return _firebase_app
    if _firebase_init_attempted:
        return None
    _firebase_init_attempted = True

    if not getattr(settings, "FIREBASE_ENABLED", False):
        return None

    creds = _load_service_account()
    if not creds:
        logger.warning("Firebase activé mais aucun service account valide n'est configuré.")
        return None

    try:
        import firebase_admin
        from firebase_admin import credentials

        if firebase_admin._apps:
            _firebase_app = firebase_admin.get_app()
            return _firebase_app
        _firebase_app = firebase_admin.initialize_app(credentials.Certificate(creds))
        return _firebase_app
    except Exception:
        logger.exception("Initialisation Firebase impossible.")
        return None


def push_enabled() -> bool:
    return bool(getattr(settings, "FIREBASE_ENABLED", False) and _get_firebase_app() is not None)


def _absolute_link(link: str) -> str:
    link = (link or "").strip()
    if not link:
        return ""
    if link.startswith(("http://", "https://")):
        return link
    base = (getattr(settings, "FRONTEND_URL", "") or "").rstrip("/")
    if not base:
        return link
    return f"{base}/{link.lstrip('/')}"


def send_push_to_user(
    *,
    user,
    title: str,
    body: str,
    link: str = "",
    data: dict[str, Any] | None = None,
    notification_type: str = "INFO",
) -> dict:
    """Envoie une notification push FCM aux tokens actifs de l'utilisateur.

    Retourne un résumé {sent, failed, deactivated, skipped_reason?}.
    N'échoue jamais bruyamment: les erreurs sont journalisées.
    """
    app = _get_firebase_app()
    if app is None:
        return {"sent": 0, "failed": 0, "deactivated": 0, "skipped_reason": "firebase_not_configured"}

    try:
        from firebase_admin import messaging
    except Exception:
        logger.exception("firebase_admin.messaging indisponible.")
        return {"sent": 0, "failed": 0, "deactivated": 0, "skipped_reason": "firebase_sdk_missing"}

    # Respecte les préférences utilisateur (notification_settings JSON).
    prefs = getattr(user, "notification_settings", None) or {}
    if isinstance(prefs, dict):
        if prefs.get("push_enabled") is False:
            return {"sent": 0, "failed": 0, "deactivated": 0, "skipped_reason": "disabled_by_user"}
        type_key = str(notification_type or "").lower()
        if type_key and prefs.get(type_key) is False:
            return {"sent": 0, "failed": 0, "deactivated": 0, "skipped_reason": "disabled_by_type"}

    from .models import DeviceToken

    tokens = list(
        DeviceToken.objects.filter(user=user, is_active=True, provider="fcm").values_list("token", flat=True)
    )
    if not tokens:
        return {"sent": 0, "failed": 0, "deactivated": 0, "skipped_reason": "no_tokens"}

    abs_link = _absolute_link(link)
    str_data = {str(k): str(v) for k, v in (data or {}).items() if v is not None}
    str_data.setdefault("type", str(notification_type or "INFO"))
    if abs_link:
        str_data.setdefault("link", abs_link)
    elif link:
        str_data.setdefault("link", str(link))

    # FCM limite à 500 tokens par multicast.
    sent = failed = deactivated = 0
    for i in range(0, len(tokens), 500):
        batch = tokens[i:i + 500]
        message = messaging.MulticastMessage(
            tokens=batch,
            notification=messaging.Notification(title=title[:120], body=(body or "")[:500]),
            data=str_data,
            webpush=messaging.WebpushConfig(
                fcm_options=messaging.WebpushFCMOptions(link=abs_link) if abs_link else None
            ) if abs_link else None,
        )
        try:
            response = messaging.send_each_for_multicast(message, app=app)
        except Exception:
            logger.exception("Envoi FCM impossible (batch)." )
            failed += len(batch)
            continue

        sent += response.success_count
        failed += response.failure_count
        invalid = []
        for idx, resp in enumerate(response.responses):
            if resp.success:
                continue
            err = resp.exception
            code = getattr(err, "code", "") or ""
            msg = str(err).lower()
            # Tokens invalides / non enregistrés -> désactiver.
            if any(x in msg for x in ["not registered", "invalid registration", "unregistered", "invalid argument"]) or "registration-token-not-registered" in code:
                invalid.append(batch[idx])
        if invalid:
            deactivated += DeviceToken.objects.filter(token__in=invalid, user=user).update(is_active=False)

    return {"sent": sent, "failed": failed, "deactivated": deactivated}
