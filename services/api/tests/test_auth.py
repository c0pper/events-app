"""Auth flows: signup, verification, signin, refresh, password reset, providers."""

import jwt as pyjwt
import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from events_api.core.auth import provider_verifier
from events_api.core.config import DEV_SECRET, Settings

ISSUERS = {"apple": "https://appleid.apple.com", "google": "https://accounts.google.com"}


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def provider_id_token(
    provider: str,
    subject: str,
    email: str,
    email_verified: bool = True,
    issuer: str | None = None,
) -> str:
    """Craft a provider ID token accepted by the local (unverified) stand-in."""
    claims = {
        "sub": subject,
        "email": email,
        "email_verified": email_verified,
        "iss": issuer or ISSUERS[provider],
    }
    return pyjwt.encode(claims, "unused-signing-key-long-enough-to-not-warn", algorithm="HS256")


# --- Email + password ---------------------------------------------------------


async def test_signup_creates_unverified_consumer(client, api):
    response = await client.post(
        f"{api}/auth/signup",
        json={"email": "Nuova@Example.com", "password": "password123"},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["user"]["email"] == "nuova@example.com"
    assert body["user"]["email_verified"] is False
    assert body["user"]["is_consumer"] is True
    assert body["user"]["is_admin"] is False
    assert body["message"]


async def test_signup_rejects_duplicate_email(client, api, register_and_verify):
    await register_and_verify("dupe@example.com")
    response = await client.post(
        f"{api}/auth/signup",
        json={"email": "DUPE@example.com", "password": "password123"},
    )
    assert response.status_code == 409


async def test_signin_requires_verified_email(client, api, email_capture):
    await client.post(
        f"{api}/auth/signup",
        json={"email": "sospeso@example.com", "password": "password123"},
    )
    assert "sospeso@example.com" in email_capture.verification
    response = await client.post(
        f"{api}/auth/signin",
        json={"email": "sospeso@example.com", "password": "password123"},
    )
    assert response.status_code == 403


async def test_verify_email_returns_tokens_and_activates_account(
    client, api, register_and_verify
):
    tokens = await register_and_verify()
    assert tokens["token_type"] == "bearer"
    assert tokens["access_token"] and tokens["refresh_token"]

    response = await client.post(
        f"{api}/auth/signin",
        json={"email": "utente@example.com", "password": "password123"},
    )
    assert response.status_code == 200, response.text

    me = await client.get(f"{api}/me", headers=bearer(tokens["access_token"]))
    assert me.status_code == 200
    assert me.json()["email_verified"] is True


async def test_verify_email_rejects_access_token(client, api, register_and_verify):
    tokens = await register_and_verify()
    response = await client.post(
        f"{api}/auth/verify-email", json={"token": tokens["access_token"]}
    )
    assert response.status_code == 401


async def test_signin_rejects_wrong_password(client, api, register_and_verify):
    await register_and_verify()
    response = await client.post(
        f"{api}/auth/signin",
        json={"email": "utente@example.com", "password": "wrong-password"},
    )
    assert response.status_code == 401


async def test_signin_unknown_email_is_indistinguishable(client, api):
    response = await client.post(
        f"{api}/auth/signin",
        json={"email": "nessuno@example.com", "password": "password123"},
    )
    assert response.status_code == 401


async def test_refresh_returns_new_token_pair(client, api, register_and_verify):
    tokens = await register_and_verify()
    response = await client.post(f"{api}/auth/refresh", json=tokens)
    assert response.status_code == 200, response.text
    new_tokens = response.json()
    assert new_tokens["token_type"] == "bearer"

    me = await client.get(f"{api}/me", headers=bearer(new_tokens["access_token"]))
    assert me.status_code == 200


async def test_refresh_rejects_access_token(client, api, register_and_verify):
    tokens = await register_and_verify()
    response = await client.post(
        f"{api}/auth/refresh", json={"refresh_token": tokens["access_token"]}
    )
    assert response.status_code == 401


async def test_password_reset_flow_invalidates_old_tokens(
    client, api, register_and_verify, email_capture
):
    tokens = await register_and_verify()

    response = await client.post(
        f"{api}/auth/password-reset/request", json={"email": "utente@example.com"}
    )
    assert response.status_code == 200
    assert response.json()["message"]

    # refresh tokens must not be usable as reset tokens
    response = await client.post(
        f"{api}/auth/password-reset/confirm",
        json={"token": tokens["refresh_token"], "new_password": "password456"},
    )
    assert response.status_code == 401

    reset_token = email_capture.resets["utente@example.com"]
    response = await client.post(
        f"{api}/auth/password-reset/confirm",
        json={"token": reset_token, "new_password": "password456"},
    )
    assert response.status_code == 200, response.text

    # token_version was bumped: old access and refresh tokens are dead
    assert (
        await client.get(f"{api}/me", headers=bearer(tokens["access_token"]))
    ).status_code == 401
    response = await client.post(
        f"{api}/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert response.status_code == 401

    # the new password works, the old one does not
    response = await client.post(
        f"{api}/auth/signin",
        json={"email": "utente@example.com", "password": "password123"},
    )
    assert response.status_code == 401
    response = await client.post(
        f"{api}/auth/signin",
        json={"email": "utente@example.com", "password": "password456"},
    )
    assert response.status_code == 200, response.text


async def test_password_reset_request_is_oblivious_to_unknown_email(client, api):
    response = await client.post(
        f"{api}/auth/password-reset/request", json={"email": "sconosciuto@example.com"}
    )
    assert response.status_code == 200
    assert response.json()["message"]


# --- Apple / Google provider boundary ----------------------------------------


async def test_provider_signin_creates_verified_user(client, api):
    id_token = provider_id_token("google", "google-123", "google-user@example.com")
    response = await client.post(
        f"{api}/auth/provider/signin", json={"provider": "google", "id_token": id_token}
    )
    assert response.status_code == 200, response.text
    tokens = response.json()
    assert tokens["token_type"] == "bearer"

    me = await client.get(f"{api}/me", headers=bearer(tokens["access_token"]))
    assert me.status_code == 200
    body = me.json()
    assert body["email"] == "google-user@example.com"
    assert body["email_verified"] is True

    # signing in again with the same provider subject must not duplicate the user
    response = await client.post(
        f"{api}/auth/provider/signin", json={"provider": "google", "id_token": id_token}
    )
    assert response.status_code == 200
    again = await client.get(
        f"{api}/me", headers=bearer(response.json()["access_token"])
    )
    assert again.json()["id"] == body["id"]


async def test_provider_signin_conflicts_with_existing_email_account(
    client, api, register_and_verify
):
    await register_and_verify("locale@example.com")
    id_token = provider_id_token("apple", "apple-9", "locale@example.com")
    response = await client.post(
        f"{api}/auth/provider/signin", json={"provider": "apple", "id_token": id_token}
    )
    assert response.status_code == 409


async def test_provider_signin_requires_verified_provider_email(client, api):
    id_token = provider_id_token(
        "google", "google-456", "non-verificato@example.com", email_verified=False
    )
    response = await client.post(
        f"{api}/auth/provider/signin", json={"provider": "google", "id_token": id_token}
    )
    assert response.status_code == 403


async def test_provider_signin_rejects_bad_claims(client, api):
    # missing subject
    no_sub = provider_id_token("google", "", "anon@example.com")
    response = await client.post(
        f"{api}/auth/provider/signin", json={"provider": "google", "id_token": no_sub}
    )
    assert response.status_code == 401

    # issuer that belongs to the other provider
    wrong_issuer = provider_id_token(
        "apple", "apple-1", "a@example.com", issuer=ISSUERS["google"]
    )
    response = await client.post(
        f"{api}/auth/provider/signin",
        json={"provider": "apple", "id_token": wrong_issuer},
    )
    assert response.status_code == 401


async def test_provider_link_attaches_to_current_user(client, api, register_and_verify):
    tokens = await register_and_verify()
    id_token = provider_id_token("apple", "apple-77", "utente@example.com")
    response = await client.post(
        f"{api}/auth/provider/link",
        json={"provider": "apple", "id_token": id_token},
        headers=bearer(tokens["access_token"]),
    )
    assert response.status_code == 200, response.text

    # the same user cannot link the same provider twice
    other = provider_id_token("apple", "apple-78", "utente@example.com")
    response = await client.post(
        f"{api}/auth/provider/link",
        json={"provider": "apple", "id_token": other},
        headers=bearer(tokens["access_token"]),
    )
    assert response.status_code == 409


async def test_provider_link_conflicts_when_subject_is_taken(
    client, api, register_and_verify
):
    first = await register_and_verify("primo@example.com")
    second = await register_and_verify("secondo@example.com")

    id_token = provider_id_token("google", "google-shared", "primo@example.com")
    response = await client.post(
        f"{api}/auth/provider/link",
        json={"provider": "google", "id_token": id_token},
        headers=bearer(first["access_token"]),
    )
    assert response.status_code == 200

    response = await client.post(
        f"{api}/auth/provider/link",
        json={"provider": "google", "id_token": id_token},
        headers=bearer(second["access_token"]),
    )
    assert response.status_code == 409


async def test_provider_signin_requires_authentication_for_linking(client, api):
    id_token = provider_id_token("google", "google-x", "anonimo@example.com")
    response = await client.post(
        f"{api}/auth/provider/link",
        json={"provider": "google", "id_token": id_token},
    )
    assert response.status_code == 401


async def test_provider_boundary_is_disabled_when_not_allowed(
    monkeypatch, client, api
):
    import events_api.core.auth as auth_module

    monkeypatch.setattr(
        auth_module.settings, "allow_unverified_provider_tokens", False
    )
    id_token = provider_id_token("google", "google-off", "off@example.com")
    with pytest.raises(HTTPException) as exc_info:
        await provider_verifier.verify("google", id_token)
    assert exc_info.value.status_code == 503

    response = await client.post(
        f"{api}/auth/provider/signin",
        json={"provider": "google", "id_token": id_token},
    )
    assert response.status_code == 503


def test_production_settings_force_real_secret_and_disable_provider_stubs():
    with pytest.raises(ValidationError):
        Settings(environment="production", secret_key=DEV_SECRET)

    production = Settings(environment="production", secret_key="a-real-secret")
    assert production.allow_unverified_provider_tokens is False
