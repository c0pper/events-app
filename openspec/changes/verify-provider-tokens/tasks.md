# Tasks

## 1. API verifier core

- [ ] 1.1 Add `cryptography` dependency and provider settings (`google_client_ids`, `apple_client_ids`, JWKS URL overrides); extend production validation to require at least one provider's client IDs and keep the stub flag off; verify settings tests for acceptance/rejection.
- [ ] 1.2 Implement `JwksProviderVerifier` with async JWKS fetch, TTL cache, single refresh on unknown `kid` (rate-limited), RS256 verification, issuer/audience/expiry (30 s leeway) and nonce checks (Google equality, Apple SHA-256 hex); verify unit tests with generated RSA keys cover valid, bad signature, expired, wrong issuer, wrong audience, unknown kid refresh and nonce mismatch.
- [ ] 1.3 Normalise `email_verified` (bool or string) and make `ProviderIdentity.email` optional; verify unit tests for string `"true"`/`"false"` and missing email.

## 2. API wiring and edge cases

- [ ] 2.1 Select the verifier in `get_provider_verifier` from settings (stub only when allowed; real verifier with configured client IDs and JWKS URLs otherwise; unconfigured provider rejects); verify tests for stub-disabled 503/401 behaviour and production mode.
- [ ] 2.2 Accept optional `nonce` in `ProviderRequest` and pass it to verification; verify integration tests for matching/mismatched nonce.
- [ ] 2.3 Update provider sign-in to resolve linked accounts by subject before requiring an email; verify integration tests: returning Apple token without email signs in the linked account, unknown subject without email is rejected, new provider users are created verified.
- [ ] 2.4 Run existing provider conflict/link integration tests against the real verifier with mocked JWKS; verify 409 email-collision, idempotent link, cross-account link conflict still pass; document API provider env and setup in `services/api/README.md` and `.env.example`.

## 3. Mobile provider token acquisition

- [ ] 3.1 Install `expo-apple-authentication`, `expo-auth-session` and `expo-crypto` and configure the Apple plugin/entitlement in `app.json`; verify `npx expo prebuild --platform android --no-install` and `npx tsc --noEmit` succeed.
- [ ] 3.2 Add `src/auth/providers.ts` returning provider ID tokens (and nonce where used) or null on cancel, plus API client functions `providerSignin(provider, id_token, nonce?)` and `providerLink(...)`; verify jest unit tests for cancellation and error-message mapping (401/403/409).
- [ ] 3.3 Document `EXPO_PUBLIC_GOOGLE_*` client-ID env variables and Apple setup in `.env.example` and `apps/mobile/README.md`; verify names match the code.

## 4. Mobile provider UI

- [ ] 4.1 Add "Continua con Apple" (iOS only) and "Continua con Google" buttons to the signed-out account modal, wiring success to `useSession` and cancel to a silent signed-out state; verify with `npx tsc --noEmit`, `npx expo lint` and the emulator visual pass showing the Google button and hidden Apple button on Android.
- [ ] 4.2 Handle HTTP 409 email collision with sign-in-then-link guidance and add a "Collega Apple/Google" action in the signed-in account area; verify via jest logic tests and emulator screenshots of the guidance text.
- [ ] 4.3 Verify session persistence after provider sign-in and sign-out clearing via existing session tests/live jest project; verify `npm test` passes.

## 5. End-to-end verification with real credentials

- [ ] 5.1 Create Apple Developer (bundle ID, Sign in with Apple capability) and Google Cloud OAuth client IDs; configure API and mobile env variables; verify API logs show successful JWKS verification for both providers.
- [ ] 5.2 Build the dev/release client and sign in with Apple on iOS and Google on Android/iOS on a device or simulator; verify both create/link accounts and persist sessions, and record the result and steps in `apps/mobile/README.md`.

## 6. Wrap-up

- [ ] 6.1 Run `uv run ruff check .`, `uv run pytest -q` (API) and `npm test`, `npx tsc --noEmit`, `npx expo lint` (mobile); verify all pass.
- [ ] 6.2 Update the real-provider-verification item in `.scratch/m1/map.md` with status, commit reference and any remaining credential-blocked note.
