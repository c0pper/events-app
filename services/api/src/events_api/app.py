from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from events_api.core.config import get_settings
from events_api.routers import admin, auth, events, health, me

settings = get_settings()

app = FastAPI(title=settings.app_name)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(health.router)
app.include_router(auth.router, prefix=settings.api_prefix)
app.include_router(events.router, prefix=settings.api_prefix)
app.include_router(me.router, prefix=settings.api_prefix)
app.include_router(admin.router, prefix=settings.api_prefix)


@app.get("/")
async def root() -> dict[str, str]:
    return {"app": settings.app_name, "status": "ok"}
