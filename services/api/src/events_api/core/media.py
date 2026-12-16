from events_api.core.config import get_settings

settings = get_settings()


def media_url(object_key: str | None) -> str | None:
    if not object_key:
        return None
    return f"http://{settings.minio_endpoint}/{settings.minio_bucket}/{object_key}"
