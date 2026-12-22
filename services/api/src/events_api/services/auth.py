from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from events_api.core.auth import (
    access_token,
    email_verification_token,
    hash_password,
    password_reset_token,
    refresh_token,
    verify_password,
)
from events_api.models.auth import AuthProvider
from events_api.models.user import User
from events_api.schemas.auth import TokenPair


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    result = await db.execute(select(User).where(User.email == email.lower()))
    return result.scalar_one_or_none()


async def create_user(
    db: AsyncSession,
    *,
    email: str,
    password: str | None = None,
    email_verified: bool = False,
    commit: bool = True,
) -> User:
    user = User(
        email=email.lower(),
        password_hash=hash_password(password) if password else None,
        email_verified=email_verified,
    )
    db.add(user)
    if commit:
        await _commit_user(db, user)
    else:
        # Flush so the caller can use user.id (e.g. to link a provider)
        # while keeping the insert inside its own transaction.
        try:
            await db.flush()
        except IntegrityError as exc:
            await db.rollback()
            raise ValueError("Email is already registered") from exc
    return user


async def _commit_user(db: AsyncSession, user: User) -> None:
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise ValueError("Email is already registered") from exc
    await db.refresh(user)


def token_pair(user: User) -> TokenPair:
    return TokenPair(
        access_token=access_token(user),
        refresh_token=refresh_token(user),
    )


def verification_token_for(user: User) -> str:
    return email_verification_token(user)


def reset_token_for(user: User) -> str:
    return password_reset_token(user)


def authenticate(user: User | None, password: str) -> bool:
    if user is None or user.password_hash is None:
        return False
    return verify_password(password, user.password_hash)


async def find_provider_user(
    db: AsyncSession, provider: str, subject: str
) -> User | None:
    result = await db.execute(
        select(User)
        .join(AuthProvider, AuthProvider.user_id == User.id)
        .where(AuthProvider.provider == provider)
        .where(AuthProvider.subject == subject)
    )
    return result.scalar_one_or_none()


async def link_provider(
    db: AsyncSession, user: User, provider: str, subject: str, commit: bool = True
) -> AuthProvider:
    link = AuthProvider(user_id=user.id, provider=provider, subject=subject)
    db.add(link)
    if commit:
        try:
            await db.commit()
        except IntegrityError as exc:
            await db.rollback()
            raise ValueError("Provider is already linked to an account") from exc
    return link
