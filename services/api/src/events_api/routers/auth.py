from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from events_api.core.auth import (
    EmailSender,
    ProviderVerifier,
    TokenPurpose,
    decode_token,
    get_current_user,
    get_email_sender,
    get_provider_verifier,
    hash_password,
    load_refresh_user,
    user_from_token_payload,
)
from events_api.db.session import get_db
from events_api.models.user import User
from events_api.schemas.auth import (
    MessageResponse,
    PasswordResetConfirm,
    PasswordResetRequest,
    ProviderRequest,
    RefreshRequest,
    SignInRequest,
    SignupRequest,
    SignupResponse,
    TokenPair,
    UserPublic,
    VerifyEmailRequest,
)
from events_api.services.auth import (
    authenticate,
    create_user,
    find_provider_user,
    get_user_by_email,
    link_provider,
    reset_token_for,
    token_pair,
    verification_token_for,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _email_conflict() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT, detail="Email is already registered"
    )


def _provider_conflict() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="This provider is already linked to another account",
    )


@router.post("/signup", response_model=SignupResponse, status_code=status.HTTP_201_CREATED)
async def signup(
    body: SignupRequest,
    db: AsyncSession = Depends(get_db),
    sender: EmailSender = Depends(get_email_sender),
) -> SignupResponse:
    if await get_user_by_email(db, body.email) is not None:
        raise _email_conflict()
    try:
        user = await create_user(db, email=body.email, password=body.password)
    except ValueError as exc:
        raise _email_conflict() from exc

    await sender.send_verification_email(user.email, verification_token_for(user))
    return SignupResponse(user=UserPublic.model_validate(user))


@router.post("/verify-email", response_model=TokenPair)
async def verify_email(
    body: VerifyEmailRequest, db: AsyncSession = Depends(get_db)
) -> TokenPair:
    payload = decode_token(body.token, TokenPurpose.verify_email)
    user = await user_from_token_payload(payload, db)
    user.email_verified = True
    await db.commit()
    return token_pair(user)


@router.post("/signin", response_model=TokenPair)
async def signin(body: SignInRequest, db: AsyncSession = Depends(get_db)) -> TokenPair:
    user = await get_user_by_email(db, body.email)
    if not authenticate(user, body.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password"
        )
    if not user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Email address is not verified"
        )
    return token_pair(user)


@router.post("/refresh", response_model=TokenPair)
async def refresh(
    body: RefreshRequest, db: AsyncSession = Depends(get_db)
) -> TokenPair:
    user = await load_refresh_user(body.refresh_token, db)
    if not user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Email address is not verified"
        )
    return token_pair(user)


@router.post("/password-reset/request", response_model=MessageResponse)
async def request_password_reset(
    body: PasswordResetRequest,
    db: AsyncSession = Depends(get_db),
    sender: EmailSender = Depends(get_email_sender),
) -> MessageResponse:
    user = await get_user_by_email(db, body.email)
    if user is not None:
        await sender.send_password_reset_email(user.email, reset_token_for(user))
    return MessageResponse(
        message="Se l'indirizzo è registrato, riceverai un'email per reimpostare la password."
    )


@router.post("/password-reset/confirm", response_model=MessageResponse)
async def confirm_password_reset(
    body: PasswordResetConfirm, db: AsyncSession = Depends(get_db)
) -> MessageResponse:
    payload = decode_token(body.token, TokenPurpose.password_reset)
    user = await user_from_token_payload(payload, db)
    user.password_hash = hash_password(body.new_password)
    user.token_version += 1
    await db.commit()
    return MessageResponse(message="Password aggiornata.")


@router.post("/provider/signin", response_model=TokenPair)
async def provider_signin(
    body: ProviderRequest,
    db: AsyncSession = Depends(get_db),
    verifier: ProviderVerifier = Depends(get_provider_verifier),
) -> TokenPair:
    identity = await verifier.verify(body.provider, body.id_token)
    if not identity.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Provider email address is not verified",
        )

    user = await find_provider_user(db, identity.provider, identity.subject)
    if user is None:
        if await get_user_by_email(db, identity.email) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists. Sign in and link the provider.",
            )
        try:
            user = await create_user(
                db, email=identity.email, email_verified=True, commit=False
            )
        except ValueError as exc:
            # Lost a race against a signup using the same email.
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists. Sign in and link the provider.",
            ) from exc
        try:
            await link_provider(
                db, user, identity.provider, identity.subject, commit=True
            )
        except ValueError as exc:
            raise _provider_conflict() from exc
        await db.refresh(user)
    elif not user.email_verified:
        user.email_verified = True
        await db.commit()

    return token_pair(user)


@router.post("/provider/link", response_model=MessageResponse)
async def link_identity_provider(
    body: ProviderRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    verifier: ProviderVerifier = Depends(get_provider_verifier),
) -> MessageResponse:
    identity = await verifier.verify(body.provider, body.id_token)
    if not identity.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Provider email address is not verified",
        )

    existing = await find_provider_user(db, identity.provider, identity.subject)
    if existing is not None and existing.id != user.id:
        raise _provider_conflict()

    try:
        await link_provider(db, user, identity.provider, identity.subject)
    except ValueError as exc:
        raise _provider_conflict() from exc
    return MessageResponse(message="Provider collegato.")
