from enum import StrEnum


class Role(StrEnum):
    consumer = "consumer"
    venue_manager = "venue_manager"
    admin = "admin"


class EventStatus(StrEnum):
    scheduled = "scheduled"
    cancelled = "cancelled"
    postponed = "postponed"
    sold_out = "sold_out"
    ended = "ended"


class PriceType(StrEnum):
    free = "free"
    paid = "paid"


class VenueVerification(StrEnum):
    unverified = "unverified"
    pending = "pending"
    verified = "verified"
    suspended = "suspended"


class SourceListingStatus(StrEnum):
    pending = "pending"
    published = "published"
    rejected = "rejected"
