# Proposal

## Why

Every authentication and anonymous public endpoint is currently unlimited: sign-in and password-reset requests can be brute-forced or used to flood email, and the public read and outbound-click endpoints can be scraped freely. Rate limiting is a prerequisite for real email delivery and for exposing the hosted M1 API publicly (see ADR 0010 and `.scratch/m1/map.md`).

## What Changes

- Add configurable per-client rate limits to authentication endpoints: signup, email verification and verification-email resend, sign-in, token refresh, password-reset request and confirm, provider sign-in and provider link.
- Add configurable per-client rate limits to anonymous public endpoints: event list, event detail and outbound Ticket Link click recording.
- Reject over-limit requests with HTTP 429 and a `Retry-After` header before any side effect: no email handed to the sender, no token issued, no password checked, no outbound click recorded.
- Identify clients by connection IP (with an opt-in trusted-proxy header setting); account-scoped auth buckets also key on the submitted email.
- Keep the limiter store behind an interface so a shared store can replace the default in-process store for multi-instance deployments later.

## Capabilities

### New Capabilities
- `api-rate-limiting`: throttling behaviour for authentication and anonymous public API endpoints — scopes, limits, rejection response, side-effect suppression and configuration.

### Modified Capabilities
None.

## Impact

- `services/api/src/events_api/core/config.py` (limit and proxy settings)
- new limiter module under `services/api/src/events_api/core/`
- `services/api/src/events_api/routers/auth.py`, `events.py` and app wiring in `app.py`
- API tests (`services/api/tests/`), `.env.example`, `services/api/README.md`
- No mobile changes.
