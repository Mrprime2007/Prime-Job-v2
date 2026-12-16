"""Envoi d'emails transactionnels Prime Job (HTML + texte brut).

L'objectif est de centraliser la mise en forme des emails afin que tous les
modules (comptes, candidatures, services, messagerie) envoient des messages
cohérents et lisibles, quel que soit le fournisseur SMTP configuré.
"""

from __future__ import annotations

import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)

DEFAULT_CATEGORY_LABELS = {
    "NOUVELLE_CANDIDATURE": "Nouvelle candidature",
    "STATUT_CANDIDATURE": "Suivi de candidature",
    "DEMANDE_SERVICE": "Demande de service",
    "MESSAGE": "Nouveau message",
    "VERIFICATION_EMAIL": "Vérification de compte",
    "INFO": "Notification",
}


def frontend_url(path: str = "") -> str:
    """Construit une URL absolue vers le frontend (pour les liens d'email)."""
    base = getattr(settings, "FRONTEND_URL", "http://localhost:3000").rstrip("/")
    if not path:
        return base
    return f"{base}/{path.lstrip('/')}"


def _absolute_url(link: str) -> str:
    if not link:
        return ""
    if link.startswith(("http://", "https://")):
        return link
    return frontend_url(link)


def send_email(
    subject: str,
    recipient_email: str,
    *,
    template: str = "emails/notification.html",
    context: dict | None = None,
    text_body: str | None = None,
) -> bool:
    """Envoie un email HTML avec repli texte brut.

    Retourne ``True`` si l'envoi a été accepté par le backend email, ``False``
    en cas d'échec (l'erreur est journalisée sans casser le parcours métier).
    """
    if not recipient_email:
        return False

    ctx = {
        "subject": subject,
        "logo_url": getattr(settings, "EMAIL_LOGO_URL", frontend_url("/logo.png")),
        **(context or {}),
    }

    try:
        html_body = render_to_string(template, ctx)
    except Exception:  # pragma: no cover - template manquant
        logger.exception("Template email introuvable : %s", template)
        html_body = None

    if text_body is None:
        lines = [ctx.get("title", subject)]
        if ctx.get("message"):
            lines += ["", str(ctx["message"])]
        if ctx.get("cta_url"):
            lines += ["", str(ctx["cta_url"])]
        lines += ["", "— Prime Job"]
        text_body = "\n".join(lines)

    try:
        email = EmailMultiAlternatives(
            subject=subject,
            body=text_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient_email],
        )
        if html_body:
            email.attach_alternative(html_body, "text/html")
        email.send(fail_silently=False)
        return True
    except Exception:  # pragma: no cover - dépend du backend SMTP
        logger.exception("Échec de l'envoi de l'email « %s » à %s", subject, recipient_email)
        return False


def send_notification_email(
    recipient_email: str,
    *,
    title: str,
    message: str,
    link: str = "",
    notification_type: str = "INFO",
    cta_label: str = "Ouvrir Prime Job",
) -> bool:
    """Email standard pour une notification applicative."""
    cta_url = _absolute_url(link)
    return send_email(
        subject=f"Prime Job — {title}",
        recipient_email=recipient_email,
        context={
            "category_label": DEFAULT_CATEGORY_LABELS.get(notification_type, "Notification"),
            "title": title,
            "message": message,
            "cta_url": cta_url,
            "cta_label": cta_label,
        },
    )


def send_password_reset_email(recipient_email: str, code: str) -> bool:
    return send_email(
        subject="Prime Job — Code de réinitialisation du mot de passe",
        recipient_email=recipient_email,
        template="emails/password_reset.html",
        context={"code": code},
        text_body=(
            "Réinitialisation de votre mot de passe Prime Job\n\n"
            f"Votre code : {code}\n\n"
            "Si vous n'êtes pas à l'origine de cette demande, ignorez cet email."
        ),
    )


def send_verification_email(recipient_email: str, code: str, ttl_minutes: int = 10) -> bool:
    """Envoie le code OTP qui prouve que l'adresse email existe réellement."""
    return send_email(
        subject="Prime Job — Vérifiez votre adresse email",
        recipient_email=recipient_email,
        template="emails/verification_code.html",
        context={
            "recipient_email": recipient_email,
            "code": code,
            "ttl_minutes": ttl_minutes,
            "title": "Vérification de votre adresse email",
            "message": (
                "Saisissez ce code dans Prime Job pour activer votre compte. "
                "Il est valable pendant une durée limitée."
            ),
        },
        text_body=(
            "Bienvenue sur Prime Job !\n\n"
            f"Votre code de vérification : {code}\n\n"
            f"Ce code expire dans {ttl_minutes} minutes. "
            "Si vous n'êtes pas à l'origine de cette inscription, ignorez cet email."
        ),
    )


def send_welcome_email(recipient_email: str, *, full_name: str, role_label: str, highlights: list[str]) -> bool:
    return send_email(
        subject="Bienvenue sur Prime Job",
        recipient_email=recipient_email,
        template="emails/welcome.html",
        context={
            "full_name": full_name or "à vous",
            "role_label": role_label,
            "highlights": highlights,
            "cta_url": frontend_url("/connexion"),
            "cta_label": "Accéder à mon espace",
            "title": "Bienvenue sur Prime Job",
            "message": "Votre compte est prêt.",
        },
        text_body=(
            f"Bienvenue sur Prime Job, {full_name} !\n\n"
            + "\n".join(f"- {item}" for item in highlights)
            + f"\n\n{frontend_url('/connexion')}"
        ),
    )
