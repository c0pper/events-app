"""Admin presigned image uploads against real S3-compatible storage."""

import httpx
import pytest

from events_api.core.media import (
    ensure_public_bucket,
    media_url,
    storage_client,
)


def _ensure_storage_or_skip() -> None:
    try:
        ensure_public_bucket(storage_client())
    except Exception:  # noqa: BLE001 — minio/urllib3 raise several error families
        pytest.skip(
            "S3-compatible storage not reachable — start it with: "
            "docker compose -f infra/docker-compose.yml up -d s3"
        )


async def test_upload_requires_authentication(client, api):
    response = await client.post(
        f"{api}/admin/uploads/event-image", json={"content_type": "image/jpeg"}
    )
    assert response.status_code == 401


async def test_upload_rejects_consumers(client, api, register_and_verify):
    tokens = await register_and_verify()
    response = await client.post(
        f"{api}/admin/uploads/event-image",
        json={"content_type": "image/jpeg"},
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert response.status_code == 403


async def test_upload_rejects_unsupported_content_types(client, api, admin_headers):
    for content_type in ("image/gif", "video/mp4", "application/pdf"):
        response = await client.post(
            f"{api}/admin/uploads/event-image",
            json={"content_type": content_type},
            headers=admin_headers,
        )
        assert response.status_code == 422, content_type


async def test_presigned_upload_roundtrip(client, api, admin_headers, domain):
    _ensure_storage_or_skip()

    response = await client.post(
        f"{api}/admin/uploads/event-image",
        json={"content_type": "image/jpeg"},
        headers=admin_headers,
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["object_key"].startswith("events/")
    assert body["object_key"].endswith(".jpg")
    assert body["expires_minutes"] == 10
    assert "/events-media/events/" in body["upload_url"]

    # upload the bytes directly to storage, as an admin client would
    payload = b"\xff\xd8\xe0fake-jpeg-bytes"
    async with httpx.AsyncClient() as http:
        put = await http.put(body["upload_url"], content=payload)
    assert put.status_code == 200, put.text

    # attach the key to an event; the public payload serves a plain URL
    venue = await domain.venue()
    event = await domain.event(venue)
    response = await client.patch(
        f"{api}/admin/events/{event.id}",
        json={"image_key": body["object_key"], "published": True},
        headers=admin_headers,
    )
    assert response.status_code == 200
    image_url = response.json()["image_url"]
    assert image_url == media_url(body["object_key"])

    # anonymous readers can fetch the image without credentials
    async with httpx.AsyncClient() as http:
        fetched = await http.get(image_url)
    assert fetched.status_code == 200
    assert fetched.content == payload


def test_media_url_handles_missing_keys():
    assert media_url(None) is None
    assert media_url("") is None
    assert media_url("events/x.jpg") == (
        "http://localhost:9000/events-media/events/x.jpg"
    )
