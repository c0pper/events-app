from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from logging import getLogger
from typing import Literal, Protocol
from uuid import UUID

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import EmailStr
from sqlalchemy.ext.asyncio import AsyncSession

from events_api.core.config import Settings, get_settings
from events_api.db.session import get_db
from events_api.models.user import User

logger = getLogger(__name__)
settings = get_settings()

MAX_PASSWORD_BYTES = 72
bearer_scheme = HTTPBearer(auto_error=False)


class TokenPurpose(StrEnum):
    access = "access"
    refresh = "refresh"
    verify_email = "verify_email"
    password_reset = "password_reset"


ProviderName = Literal["apple", "google"]


def hash_password(password: str) -> str:
    raw = password.encode("utf-8")
    if len(raw) > MAX_PASSWORD_BYTES:
        raise ValueError("Password must be at most 72 bytes when encoded")
    return bcrypt.hashpw(raw, bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("ascii"))
    except (ValueError, UnicodeEncodeError):
        return False


def create_token(user: User, purpose: TokenPurpose, ttl: timedelta) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user.id),
        "purpose": purpose.value,
        "ver": user.token_version,
        "iat": int(now.timestamp()),
        "exp": int((now + ttl).timestamp()),
    }
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def invalid_token(detail: str = "Invalid or expired token") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def decode_token(token: str, purpose: TokenPurpose) -> dict[str, object]:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
    except jwt.PyJWTError as exc:
        raise invalid_token() from exc
    if payload.get("purpose") != purpose.value:
        raise invalid_token("Token purpose does not match this operation")
    return payload


async def user_from_token_payload(payload: dict[str, object], db: AsyncSession) -> User:
    try:
        user_id = UUID(str(payload["sub"]))
        token_version = int(payload["ver"])
    except (KeyError, TypeError, ValueError) as exc:
        raise invalid_token() from exc

    user = await db.get(User, user_id)
    if user is None or user.token_version != token_version:
        raise invalid_token()
    return user


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise invalid_token("Not authenticated")
    payload = decode_token(credentials.credentials, TokenPurpose.access)
    user = await user_from_token_payload(payload, db)
    if not user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Email address is not verified"
        )
    return user


async def get_current_admin(user: User = Depends(get_current_user)) -> User:
    if not user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return user


async def load_refresh_user(refresh_token: str, db: AsyncSession) -> User:
    payload = decode_token(refresh_token, TokenPurpose.refresh)
    return await user_from_token_payload(payload, db)


def access_token(user: User, config: Settings = settings) -> str:
    return create_token(user, TokenPurpose.access, config.access_token_ttl)


def refresh_token(user: User, config: Settings = settings) -> str:
    return create_token(user, TokenPurpose.refresh, config.refresh_token_ttl)


def email_verification_token(user: User, config: Settings = settings) -> str:
    return create_token(user, TokenPurpose.verify_email, config.verification_token_ttl)


def password_reset_token(user: User, config: Settings = settings) -> str:
    return create_token(user, TokenPurpose.password_reset, config.password_reset_ttl)


@dataclass(frozen=True)
class ProviderIdentity:
    provider: ProviderName
    subject: str
    email: EmailStr
    email_verified: bool


class ProviderVerifier(Protocol):
    async def verify(self, provider: ProviderName, id_token: str) -> ProviderIdentity: ...


class UnverifiedProviderVerifier:
    """Local stand-in for real Apple/Google ID-token verification.

    It decodes claims without checking the signature and is disabled automatically
    when ENVIRONMENT=production. Replace this dependency with a verifier that
    checks signatures, issuer and audience before deploying.
    """

    async def verify(self, provider: ProviderName, id_token: str) -> ProviderIdentity:
        if not settings.allow_unverified_provider_tokens:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Provider token verification is not configured",
            )
        try:
            claims = jwt.decode(
                id_token,
                options={"verify_signature": False, "verify_aud": False},
            )
        except jwt.PyJWTError as exc:
            raise invalid_token("Invalid provider token") from exc

        subject = str(claims.get("sub") or "")
        email = str(claims.get("email") or "")
        issuer = str(claims.get("iss") or "").lower()
        if not subject or not email:
            raise invalid_token("Provider token is missing sub or email")
        if issuer and provider not in issuer:
            raise invalid_token("Provider token issuer does not match provider")

        verified = claims.get("email_verified", False)
        if isinstance(verified, str):
            verified = verified.lower() == "true"

        return ProviderIdentity(
            provider=provider,
            subject=subject,
            email=EmailStr(email),
            email_verified=bool(verified),
        )


provider_verifier = UnverifiedProviderVerifier()


def get_provider_verifier() -> ProviderVerifier:
    return provider_verifier


class EmailSender(Protocol):
    async def send_verification_email(self, email: str, token: str) -> None: ...

    async def send_password_reset_email(self, email: str, token: str) -> None: ...


class LoggingEmailSender:
    """Development-only email transport; swap for a real sender in deployment."""

    async def send_verification_email(self, email: str, token: str) -> None:
        logger.info("Verification token for %s: %s", email, token)

    async def send_password_reset_email(self, email: str, token: str) -> None:
        logger.info("Password reset token for %s: %s", email, token)


email_sender = LoggingEmailSender()


def get_email_sender() -> EmailSender:
    return email_sender
