import re
from datetime import timedelta

import pytest
from django.core import mail
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import EmailVerificationCode, User

pytestmark = pytest.mark.django_db


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture(autouse=True)
def fast_password_hasher(settings):
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    settings.EMAIL_HOST_USER = ""
    settings.EMAIL_HOST_PASSWORD = ""


def _register_payload(email="test.otp@primejob.cm", password="Password2026!"):
    return {
        "email": email,
        "password": password,
        "first_name": "Amina",
        "last_name": "Test",
        "role": "CANDIDAT",
        "city": "Douala",
        "accepted_privacy_policy": True,
    }


def _code_from_body(body: str) -> str:
    match = re.search(r"\b\d{6}\b", body)
    assert match is not None, f"Pas de code dans le corps : {body}"
    return match.group(0)


def test_register_sends_clean_verification_email(api_client, settings):
    settings.DEFAULT_FROM_EMAIL = "Prime Job <sender@gmail.com>"
    res = api_client.post("/api/v1/auth/register/", _register_payload(), format="json")
    assert res.status_code == 201
    assert res.data["requires_verification"] is True
    assert "dev_code" not in res.data
    assert len(mail.outbox) == 1
    msg = mail.outbox[0]
    assert msg.subject == "Prime Job - Votre code de vérification"
    assert msg.from_email == "Prime Job <sender@gmail.com>"
    user = User.objects.get(email="test.otp@primejob.cm")
    assert user.is_active is False
    assert user.is_email_verified is False


def test_reregister_unverified_email_allowed_and_updates_password(api_client):
    first = api_client.post("/api/v1/auth/register/", _register_payload(password="FirstPass2026!"), format="json")
    assert first.status_code == 201

    # Réinscription dans la fenêtre de 45 s : pas de spam de nouvel email, même code conservé
    second = api_client.post(
        "/api/v1/auth/register/",
        _register_payload(password="SecondPass2026!"),
        format="json",
    )
    assert second.status_code == 201
    assert User.objects.filter(email="test.otp@primejob.cm").count() == 1
    user = User.objects.get(email="test.otp@primejob.cm")
    assert user.check_password("SecondPass2026!") is True
    assert user.check_password("FirstPass2026!") is False
    assert len(mail.outbox) == 1

    # Le premier code reste valide malgré la réinscription
    code1 = _code_from_body(mail.outbox[0].body)
    confirm = api_client.post(
        "/api/v1/auth/email-verification/confirm/",
        {"email": "test.otp@primejob.cm", "code": code1},
        format="json",
    )
    assert confirm.status_code == 200
    assert "access" in confirm.data

    # Maintenant un compte activé ne peut plus être réinscrit
    third = api_client.post(
        "/api/v1/auth/register/",
        _register_payload(password="ThirdPass2026!"),
        format="json",
    )
    assert third.status_code == 400


def test_recent_codes_remain_valid_after_resend(api_client):
    assert api_client.post("/api/v1/auth/register/", _register_payload(), format="json").status_code == 201
    code1 = _code_from_body(mail.outbox[0].body)

    # Simuler un renvoi après le délai de 45 s (le premier email arrive en retard)
    EmailVerificationCode.objects.filter(user__email="test.otp@primejob.cm").update(
        created_at=timezone.now() - timedelta(minutes=2)
    )
    resend = api_client.post(
        "/api/v1/auth/email-verification/",
        {"email": "test.otp@primejob.cm"},
        format="json",
    )
    assert resend.status_code == 200
    assert len(mail.outbox) == 2
    code2 = _code_from_body(mail.outbox[-1].body)

    # L'ancien code encore valide fonctionne toujours
    if code1 == code2:
        pytest.skip("Collision aléatoire de code OTP")
    confirm_old = api_client.post(
        "/api/v1/auth/email-verification/confirm/",
        {"email": "test.otp@primejob.cm", "code": code1},
        format="json",
    )
    assert confirm_old.status_code == 200

    # Le second code ne peut plus être utilisé une fois le compte activé
    confirm_second = api_client.post(
        "/api/v1/auth/email-verification/confirm/",
        {"email": "test.otp@primejob.cm", "code": code2},
        format="json",
    )
    assert confirm_second.status_code == 400


def test_login_unverified_account_guides_to_verification(api_client):
    assert api_client.post("/api/v1/auth/register/", _register_payload(), format="json").status_code == 201
    initial_outbox = len(mail.outbox)

    # Mauvais mot de passe -> 401 classique, pas de code envoyé
    bad = api_client.post(
        "/api/v1/auth/login/",
        {"email": "test.otp@primejob.cm", "password": "WrongPassword1!"},
        format="json",
    )
    assert bad.status_code == 401
    assert len(mail.outbox) == initial_outbox

    # Bon mot de passe mais non vérifié -> 403 structuré email_not_verified
    unverified = api_client.post(
        "/api/v1/auth/login/",
        {"email": "test.otp@primejob.cm", "password": "Password2026!"},
        format="json",
    )
    assert unverified.status_code == 403
    assert unverified.data["code"] == "email_not_verified"
    assert unverified.data["email"] == "test.otp@primejob.cm"
