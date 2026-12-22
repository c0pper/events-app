# Proposal

## Why

Apple and Google sign-in currently accept unsigned ID-token claims through `UnverifiedProviderVerifier`, which is automatically disabled when `ENVIRONMENT=production`; as a result production cannot offer two of the three required sign-in methods. The mobile app also has no Apple or Google sign-in buttons. Real token verification and native sign-in are needed for the hosted M1 account flow (ADR 0008, ADR 0010).

## What Changes

- **API verifier**: replace the unverified claim decoder with a real JWKS verifier for Apple and Google ID tokens: RS256 signature with matching `kid`, issuer, audience against configured client IDs, expiry, optional nonce, and verified-email handling (`email_verified` boolean or `"true"` string). Keys are fetched over HTTPS and cached with refresh on unknown `kid`.
- **API configuration**: settings for Google/Apple client IDs and optional JWKS URL overrides; production requires at least one provider configured and never enables the stub. The stub stays usable only in local development behind the existing flag.
- **API edge cases**: handle returning Apple sign-ins that omit the `email` claim by resolving the already-linked account by provider subject; keep existing link/conflict semantics (email collision redirects to sign-in-then-link).
- **Mobile sign-in**: add "Continua con Apple" (iOS) and "Continua con Google" (iOS/Android) buttons to the account modal using native/Expo auth flows, send the ID token (plus nonce when used) to the provider endpoints, and guide the email-already-exists case through sign-in + link.
- **Docs/tests/deps**: API unit + integration tests using locally generated RSA keys and mocked JWKS; mobile unit tests for error/config mapping; add `cryptography` to the API and `expo-apple-authentication`/`expo-auth-session`/`expo-crypto` to the mobile app; env/README docs.

## Capabilities

### New Capabilities
- `provider-token-verification`: API verification of Apple and Google ID tokens, provider configuration, production hardening and provider sign-in/link edge cases.
- `mobile-provider-sign-in`: mobile Apple/Google sign-in buttons, provider token handoff, conflict guidance and linking from the account area.

### Modified Capabilities
None.

## Impact

- `services/api/src/events_api/core/auth.py`, `core/config.py`, `routers/auth.py`, `schemas/auth.py`, `services/auth.py`, `services/api/pyproject.toml`, tests
- `apps/mobile/src/discovery/ProfileModal.tsx`, `src/api/auth.ts`, new provider-auth module, `app.json` config plugin, `package.json`
- `.env.example`, `services/api/README.md`, `apps/mobile/README.md`
- External prerequisites: Apple Developer and Google Cloud OAuth credentials for end-to-end verification; dev-client rebuild for native modules.
