from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

MAX_PASSWORD_BYTES = 72


def normalize_email(value: EmailStr) -> EmailStr:
    return EmailStr(str(value).lower())


def validate_password_bytes(value: str) -> str:
    if len(value.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise ValueError("Password must be at most 72 bytes when encoded")
    return value


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    email_verified: bool
    is_consumer: bool
    is_venue_manager: bool
    is_admin: bool
    created_at: datetime


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"


class MessageResponse(BaseModel):
    message: str


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def _lower_email(cls, value: EmailStr) -> EmailStr:
        return normalize_email(value)

    @field_validator("password")
    @classmethod
    def _check_password_bytes(cls, value: str) -> str:
        return validate_password_bytes(value)


class SignupResponse(BaseModel):
    user: UserPublic
    message: str = "Controlla la tua email per verificare l'indirizzo."


class SignInRequest(BaseModel):
    email: EmailStr
    password: str

    @field_validator("email")
    @classmethod
    def _lower_email(cls, value: EmailStr) -> EmailStr:
        return normalize_email(value)


class RefreshRequest(BaseModel):
    refresh_token: str


class VerifyEmailRequest(BaseModel):
    token: str


class PasswordResetRequest(BaseModel):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def _lower_email(cls, value: EmailStr) -> EmailStr:
        return normalize_email(value)


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def _check_password_bytes(cls, value: str) -> str:
        return validate_password_bytes(value)


class ProviderRequest(BaseModel):
    provider: Literal["apple", "google"]
    id_token: str = Field(min_length=1)


class UserExport(BaseModel):
    user: UserPublic
    saved_event_ids: list[UUID]
    followed_venue_ids: list[UUID]
