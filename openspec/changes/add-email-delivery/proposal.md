# Proposal

## Why

Account verification and password reset currently log tokens to the API console (`LoggingEmailSender`); no real email leaves the system, and the mobile app has no forgot-password, reset or verify-email handling. Any real Consumer who signs up cannot activate the account, so real email is required before hosting M1 (ADR 0010). Rate limiting (`add-api-rate-limiting`) ships first so the email-sending endpoints are not an abuse vector.

## What Changes

- **API transport**: real SMTP email transport behind the existing `EmailSender` protocol, configured by settings (host, port, credentials, sender); development keeps the console logger. Production settings refuse to start without email configuration.
- **Email content**: Italian verification and password-reset emails with plain-text and HTML bodies containing deep links (`eventsmobile://verify-email?token=...`, `eventsmobile://reset-password?token=...`).
- **API flows**: add a generic verification-email resend endpoint (`POST /api/v1/auth/verification-email/request`) that only sends to existing unverified password accounts; completing a password reset also marks the email address verified because the reset link proved inbox control.
- **Mobile app**: register the `eventsmobile` URL scheme; handle verification and reset deep links (cold and warm); add forgot-password request, reset-password form, and resend-verification action in the account modal, with Italian copy.
- **Docs/tests**: API tests for transport, templates, links and new endpoint; mobile unit tests for link parsing; README/env updates.

## Capabilities

### New Capabilities
- `account-email-delivery`: API behaviour for delivering verification and password-reset emails, resend requests, generic responses and production transport configuration.
- `mobile-account-recovery`: mobile behaviour for handling verification/reset links, requesting a password reset, setting a new password and resending verification email.

### Modified Capabilities
None.

## Impact

- `services/api/src/events_api/core/config.py`, `core/auth.py` (sender), new email template/transport module, `services/api/src/events_api/routers/auth.py`, `services/api/tests/`
- `apps/mobile/app.json` (scheme), new link parser/hook, `src/api/auth.ts`, `src/discovery/ProfileModal.tsx`, `App.tsx`/`EventMapScreen.tsx` wiring
- `.env.example`, `services/api/README.md`, `apps/mobile/README.md`
- Native rebuild of the dev client required for the new URL scheme.
