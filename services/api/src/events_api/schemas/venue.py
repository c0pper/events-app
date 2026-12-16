from uuid import UUID

from pydantic import BaseModel, ConfigDict


class VenuePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    address: str | None = None
    city: str | None = None
    province: str | None = None
    region: str
    country: str
    verification: str
    latitude: float | None = None
    longitude: float | None = None
