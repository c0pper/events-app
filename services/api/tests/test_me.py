"""Authenticated consumer endpoints: profile, saved events, followed venues."""

from uuid import uuid4

import httpx

from events_api.core.auth import access_token
from events_api.models.user import User
from events_api.services.auth import create_user


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def test_me_requires_authentication(client, api):
    response = await client.get(f"{api}/me")
    assert response.status_code == 401

    response = await client.get(f"{api}/me", headers=bearer("not-a-token"))
    assert response.status_code == 401


async def test_me_rejects_unverified_account(client, api, db):
    async with db() as session:
        user = await create_user(
            session, email="non-verificato@example.com", password="password123"
        )
    response = await client.get(f"{api}/me", headers=bearer(access_token(user)))
    assert response.status_code == 403


async def test_save_unsave_event_roundtrip(client, api, register_and_verify, domain):
    tokens = await register_and_verify()
    venue = await domain.venue()
    event = await domain.event(venue)

    response = await client.post(
        f"{api}/me/saved-events/{event.id}", headers=bearer(tokens["access_token"])
    )
    assert response.status_code == 204

    # saving twice is idempotent
    response = await client.post(
        f"{api}/me/saved-events/{event.id}", headers=bearer(tokens["access_token"])
    )
    assert response.status_code == 204

    response = await client.get(f"{api}/me/saved-events", headers=bearer(tokens["access_token"]))
    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [str(event.id)]
    assert response.json()[0]["title"] == "Serata Indie"

    response = await client.delete(
        f"{api}/me/saved-events/{event.id}", headers=bearer(tokens["access_token"])
    )
    assert response.status_code == 204
    response = await client.delete(
        f"{api}/me/saved-events/{event.id}", headers=bearer(tokens["access_token"])
    )
    assert response.status_code == 404

    response = await client.get(f"{api}/me/saved-events", headers=bearer(tokens["access_token"]))
    assert response.json() == []


async def test_save_unknown_event_returns_404(client, api, register_and_verify):
    tokens = await register_and_verify()
    response = await client.post(
        f"{api}/me/saved-events/{uuid4()}", headers=bearer(tokens["access_token"])
    )
    assert response.status_code == 404


async def test_save_requires_authentication(client, api):
    response = await client.post(f"{api}/me/saved-events/{uuid4()}")
    assert response.status_code == 401


async def test_follow_unfollow_venue_roundtrip(client, api, register_and_verify, domain):
    tokens = await register_and_verify()
    venue = await domain.venue()

    response = await client.post(
        f"{api}/me/followed-venues/{venue.id}", headers=bearer(tokens["access_token"])
    )
    assert response.status_code == 204
    response = await client.post(
        f"{api}/me/followed-venues/{venue.id}", headers=bearer(tokens["access_token"])
    )
    assert response.status_code == 204

    response = await client.get(
        f"{api}/me/followed-venues", headers=bearer(tokens["access_token"])
    )
    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [str(venue.id)]
    assert response.json()[0]["city"] == "Napoli"

    response = await client.delete(
        f"{api}/me/followed-venues/{venue.id}", headers=bearer(tokens["access_token"])
    )
    assert response.status_code == 204
    response = await client.delete(
        f"{api}/me/followed-venues/{venue.id}", headers=bearer(tokens["access_token"])
    )
    assert response.status_code == 404

    response = await client.get(
        f"{api}/me/followed-venues", headers=bearer(tokens["access_token"])
    )
    assert response.json() == []


async def test_follow_unknown_venue_returns_404(client, api, register_and_verify):
    tokens = await register_and_verify()
    response = await client.post(
        f"{api}/me/followed-venues/{uuid4()}", headers=bearer(tokens["access_token"])
    )
    assert response.status_code == 404


async def test_saved_and_followed_lists_are_private(
    client, api, register_and_verify, domain
):
    alice = await register_and_verify("alice@example.com")
    bob = await register_and_verify("bob@example.com")
    venue = await domain.venue()
    event = await domain.event(venue)

    await client.post(
        f"{api}/me/saved-events/{event.id}", headers=bearer(alice["access_token"])
    )
    await client.post(
        f"{api}/me/followed-venues/{venue.id}", headers=bearer(alice["access_token"])
    )

    # Bob sees none of Alice's items and cannot unfollow/unsave them
    response = await client.get(
        f"{api}/me/saved-events", headers=bearer(bob["access_token"])
    )
    assert response.json() == []
    response = await client.get(
        f"{api}/me/followed-venues", headers=bearer(bob["access_token"])
    )
    assert response.json() == []

    response = await client.delete(
        f"{api}/me/saved-events/{event.id}", headers=bearer(bob["access_token"])
    )
    assert response.status_code == 404
    response = await client.delete(
        f"{api}/me/followed-venues/{venue.id}", headers=bearer(bob["access_token"])
    )
    assert response.status_code == 404


async def test_export_lists_saved_and_followed_ids(
    client, api, register_and_verify, domain
):
    tokens = await register_and_verify()
    venue = await domain.venue()
    event = await domain.event(venue)

    await client.post(
        f"{api}/me/saved-events/{event.id}", headers=bearer(tokens["access_token"])
    )
    await client.post(
        f"{api}/me/followed-venues/{venue.id}", headers=bearer(tokens["access_token"])
    )

    response = await client.get(f"{api}/me/export", headers=bearer(tokens["access_token"]))
    assert response.status_code == 200
    body = response.json()
    assert body["user"]["email"] == "utente@example.com"
    assert body["saved_event_ids"] == [str(event.id)]
    assert body["followed_venue_ids"] == [str(venue.id)]


async def test_delete_account_removes_user_and_data(
    client: httpx.AsyncClient, api, register_and_verify, domain, db
):
    tokens = await register_and_verify()
    headers = bearer(tokens["access_token"])
    venue = await domain.venue()
    event = await domain.event(venue)
    await client.post(f"{api}/me/saved-events/{event.id}", headers=headers)

    profile = await client.get(f"{api}/me", headers=headers)
    user_id = profile.json()["id"]

    response = await client.delete(f"{api}/me", headers=headers)
    assert response.status_code == 204

    # the account and its rows are gone; the token no longer resolves
    response = await client.get(f"{api}/me", headers=headers)
    assert response.status_code == 401
    async with db() as session:
        from uuid import UUID

        assert await session.get(User, UUID(user_id)) is None

    # the email can be registered again
    response = await client.post(
        f"{api}/auth/signup",
        json={"email": "utente@example.com", "password": "password123"},
    )
    assert response.status_code == 201
