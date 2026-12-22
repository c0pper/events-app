"""S3-compatible object storage for event images.

Upload flow: the admin client asks this service for an upload slot, uploads
the bytes directly to object storage using the presigned URL, then stores the
returned object key on the event (`image_key`). Public event payloads expose
a plain object URL — images are public content, so the bucket is created
with a public-download policy.
"""

import json
from datetime import timedelta
from logging import getLogger
from uuid import uuid4

from minio import Minio

from events_api.core.config import get_settings

logger = getLogger(__name__)
settings = get_settings()

ALLOWED_IMAGE_TYPES = {
    "image/jpeg": "jpg",
    "image/png": "png",
    "image/webp": "webp",
}
UPLOAD_URL_TTL = timedelta(minutes=10)

_bucket_ready = False


def storage_client() -> Minio:
    return Minio(
        settings.minio_endpoint,
        access_key=settings.minio_access_key,
        secret_key=settings.minio_secret_key,
        secure=settings.minio_secure,
    )


def ensure_public_bucket(client: Minio) -> None:
    """Create the media bucket with a public-download policy (idempotent)."""
    global _bucket_ready
    if _bucket_ready:
        return
    if not client.bucket_exists(settings.minio_bucket):
        client.make_bucket(settings.minio_bucket)
    client.set_bucket_policy(
        settings.minio_bucket,
        json.dumps(
            {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Allow",
                        "Principal": {"AWS": ["*"]},
                        "Action": ["s3:GetObject"],
                        "Resource": [f"arn:aws:s3:::{settings.minio_bucket}/*"],
                    }
                ],
            }
        ),
    )
    _bucket_ready = True


def media_url(object_key: str | None) -> str | None:
    if not object_key:
        return None
    scheme = "https" if settings.minio_secure else "http"
    return f"{scheme}://{settings.minio_endpoint}/{settings.minio_bucket}/{object_key}"


def presign_event_image_upload(content_type: str) -> tuple[str, str]:
    """Return (object_key, presigned PUT URL) for a new event image slot."""
    extension = ALLOWED_IMAGE_TYPES[content_type]
    object_key = f"events/{uuid4()}.{extension}"
    client = storage_client()
    url = client.presigned_put_object(
        settings.minio_bucket, object_key, UPLOAD_URL_TTL
    )
    return object_key, url
