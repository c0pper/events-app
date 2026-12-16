from events_api.app import app

__all__ = ["app"]


def main() -> None:
    import uvicorn

    uvicorn.run("events_api.app:app", host="0.0.0.0", port=8000, reload=True)
