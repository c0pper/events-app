# Design

## Context

`EmailSender` (`core/auth.py`) exposes `send_verification_email(email, token)` and `send_password_reset_email(email, token)`; `LoggingEmailSender` only logs, and tests override `get_email_sender` with a token-capturing fake. Signup, verify-email, password-reset request/confirm endpoints and JWT purpose/`token_version` rules exist and are tested. The mobile app has a single `ProfileModal` with sign-in/sign-up views only (`src/api/auth.ts` has no reset/verify calls), `app.json` declares no `scheme` (the `exp+events-mobile` URI only exists for the dev launcher), and there is no link handling. Production settings hardening already exists in `Settings.harden_production`. The `add-api-rate-limiting` change adds buckets for the resend endpoint.

## Goals / Non-Goals

**Goals:**
- Real, provider-agnostic outgoing email with Italian templates and app deep links.
- Complete mobile recovery/verification flows without adding a navigation library.
- Production cannot boot without email transport; tests stay offline.

**Non-Goals:**
- Provider-specific API SDKs, delivery webhooks, bounce handling, marketing email.
- Web portal recovery screens (portal arrives in M3).
- Localising beyond Italian.

## Decisions

- **SMTP transport via stdlib**: new `SmtpEmailSender` using `smtplib` + `email.message.EmailMessage` (STARTTLS or SSL per settings), no new runtime dependency, works with any provider's SMTP endpoint (hosted provider chosen when deploying). Alternative (Resend/SES SDK) rejected for vendor lock and dependency weight.
- **Settings**: `smtp_host`, `smtp_port` (default 587), `smtp_username`, `smtp_password`, `smtp_starttls` (default true), `email_from` (e.g. `Eventi Campania <no-reply@…>`), `mobile_deep_link_base` (default `eventsmobile://`). Empty `smtp_host` keeps `LoggingEmailSender` in local environments; `harden_production` raises when `ENVIRONMENT=production` and `smtp_host` or `email_from` is empty.
- **Templates** in a small `core/email_templates.py` module: functions returning `(subject, text, html)` rendered as plain f-strings (no Jinja dependency). Links are built from `mobile_deep_link_base` + path + `?token=<jwt>`; JWT characters are URL-safe so no extra encoding needed.
- **Deep-link scheme `eventsmobile`**: add `"scheme": "eventsmobile"` to `apps/mobile/app.json` (prebuild regenerates the Android intent filter and iOS URL types; dev client rebuild required). Verification and reset links both carry `?token=`.
- **Resend endpoint**: `POST /api/v1/auth/verification-email/request` with `{email}` → always the same 200 generic Italian message; issues a fresh verification token and sends only when the account exists, `email_verified` is false and `password_hash` is set. Rate-limited by the email/resend bucket from `add-api-rate-limiting`.
- **Reset confirms ownership**: `password-reset/confirm` also sets `email_verified = True` (the reset token was delivered to that inbox; an unverified user who resets should not remain locked out). Existing test for password reset still applies; add coverage for the unverified case. Reset still bumps `token_version`, invalidating earlier tokens (including verification tokens) — consistent because the account is now verified.
- **Mobile link handling**: a pure `parseAccountLink(url)` helper in `src/lib/links.ts` returns `{kind: 'verify', token}`, `{kind: 'reset', token}` or `null` (unit-tested; manual regex parse avoids RN URL-polyfill differences). A `useAccountLinks` hook in `App.tsx` subscribes to `Linking.getInitialURL()` and `Linking.addEventListener('url')`, keeping the pending action in state and passing it to `EventMapScreen`/`ProfileModal`. Verify actions are processed automatically via the existing `verifyEmail` API call → `setSession(tokens)`; reset actions open the profile modal on a reset view.
- **ProfileModal view states**: extend the existing local `mode` state with `forgot`, `reset` (token, new password, confirm), `reset-done`; add a "Password dimenticata?" link on sign-in, a resend action on the 403 unverified sign-in error, and a resend action on failed verification link. No new dependencies; Italian copy stays in the component.
- **Client validation** mirrors the API: password at least 8 characters (and within the server's byte limit); show API error text via existing `ApiError`.
- **Testing**: API tests use a capturing sender that records rendered subject/text/html so tests can extract the real link and follow it end-to-end (verify and reset), plus a mocked `smtplib.SMTP` unit test for transport headers/STARTTLS. Mobile: unit tests for `parseAccountLink`; `live-api` jest project can exercise request endpoints against a running API (tokens are logged server-side, not retrievable) so UI flows are checked on the emulator via the `android-visual-pass` skill using `adb shell am start -d "eventsmobile://..."`.

## Risks / Trade-offs

- [Deliverability: SPF/DKIM/DMARC and sender domain setup] → out of code; hosting change (`host-milestone-1`) documents the domain/DNS prerequisites.
- [Email enumeration via resend timing] → response body/status identical; timing differences remain acceptable at this stage and are noted.
- [Tokens in logs] → `LoggingEmailSender` must remain local-only; production validation forbids the logging path; deploy logs avoid query strings.
- [Deep links while cold/warm] → hook handles `getInitialURL` plus stream events; manual emulator verification covers both.
- [Native rebuild needed] → adding the scheme changes the Android manifest/iOS project; task includes prebuild + rebuild of the dev client.

## Migration Plan

Additive: new settings with local defaults (logging sender continues to work), new endpoint, new mobile screens. Production rollout requires SMTP env vars (validated at boot). Existing unverified accounts created only via logs need a resend request or new signup.
