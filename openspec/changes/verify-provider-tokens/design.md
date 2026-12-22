# Design

## Context

`core/auth.py` defines `ProviderIdentity(provider, subject, email, email_verified)`, the `ProviderVerifier` protocol and `UnverifiedProviderVerifier` (decodes claims without signature verification, returns 503 when `allow_unverified_provider_tokens` is false). `Settings.harden_production` forces that flag off when `ENVIRONMENT=production`. `routers/auth.py` exposes `POST /auth/provider/signin` and `POST /auth/provider/link` (tested for conflicts and linking), and `services/auth.py` looks up by provider subject (`find_provider_user`) and links rows in `auth_providers`. The mobile `ProfileModal` only handles email/password (no provider deps in `package.json`; `app.json` has no scheme yet — the email-delivery change adds `eventsmobile`). No Apple/Google OAuth credentials exist in this environment.

## Goals / Non-Goals

**Goals:**
- Real, cached JWKS verification for Apple and Google with testable seams.
- Preserve existing provider link/conflict semantics with the real verifier.
- Native provider buttons in the app with clear conflict guidance.

**Non-Goals:**
- Web portal provider sign-in UI (portal is M3; the same API endpoints serve it).
- Server-side OAuth code exchange (mobile flows return an ID token directly; no redirect secret handling in the API).
- Token revocation checks beyond expiry.

## Decisions

- **Verifier implementation** (`JwksProviderVerifier`): `PyJWT` (`jwt.decode` with `algorithms=["RS256"]`, `jwt.PyJWK` from a JSON Web Key set) plus a small async JWKS cache. `cryptography` extra added to `pyjwt`/`pyproject.toml` for RSA verification. Issuers: `https://accounts.google.com` for Google, `https://appleid.apple.com` for Apple. JWKS URLs: Google `https://www.googleapis.com/oauth2/v3/certs`, Apple `https://appleid.apple.com/auth/keys`; both overridable by settings for tests/mocking.
- **Key cache**: per provider `{kid: key}` plus expiry from response `Cache-Control: max-age` (default 1 h, cap 24 h). Unknown `kid` triggers at most one refresh per 60 s to avoid fetching per request; network failure yields 401-style rejection (never accepts an unverified token).
- **Claims checks**: `kid` header required; `aud` may be a string or list and must intersect configured client IDs for that provider (`google_client_ids`, `apple_client_ids` as comma-separated lists in settings); `iss` exact; `exp`/`iat` with small leeway (30 s); `email_verified` normalised from bool/string; Google `nonce` equals supplied; Apple token `nonce` equals lowercase hex SHA-256 of supplied nonce. `ProviderIdentity.email` becomes optional (`EmailStr | None`) because returning Apple tokens omit it.
- **Router logic**: verify token first; require `email_verified` for tokens carrying an email; look up linked user by (provider, subject) before requiring an email; new accounts require a verified email; existing linked users sign in even when email is absent. `ProviderRequest` gains optional `nonce`.
- **Dependency injection**: `get_provider_verifier` returns `UnverifiedProviderVerifier` only when `settings.allow_unverified_provider_tokens` is true (local/tests); otherwise a `JwksProviderVerifier` built from settings (client IDs, JWKS URLs, HTTP client). A new setting `provider_verification_enabled` is not needed — the existing flag selects the mode. Production validator additionally requires `google_client_ids` or `apple_client_ids` non-empty. For each provider without client IDs configured, `verify` rejects (401) rather than skipping audience checks.
- **Local stub boundary**: keeps the existing 503 when the stub is disabled; README documents that the stub trusts unsigned claims and must never be enabled in production (validator enforces).
- **Mobile provider libraries**: `expo-apple-authentication` for Apple (iOS only; plugin/entitlement via app config; requires Apple Developer setup, bundle-id audience = Apple client ID) and `expo-auth-session` (`useIdTokenAuthRequest`) + `expo-crypto` for Google (OAuth client IDs from `EXPO_PUBLIC_GOOGLE_*` env: web/iOS/Android). Alternative `@react-native-google-signin/google-signin` rejected: needs native Firebase/Google config files per platform; the Expo auth-session flow works with dev builds and the app's existing scheme. Android Google sign-in uses the web client ID redirect plus platform client IDs per Expo docs.
- **Mobile flow**: a small `src/auth/providers.ts` module wraps both libraries and returns `{provider, idToken, nonce?} | null` (null on cancel). `ProfileModal` posts to `providerSignin`; maps API errors (401 invalid/expired token, 403 unverified email, 409 email exists → guidance text), stores session via existing `useSession`. Signed-in view gets "Collega Apple/Google" actions using `providerLink`. Apple button only rendered on iOS (`Platform.OS === 'ios'`), Google on both.
- **Tests**: API unit tests generate an RSA keypair with Node/`cryptography`, sign tokens with chosen claims/kid and inject a fake JWKS fetch (override `JwksProviderVerifier` key source via a `jwks_fetcher` dependency or mock `httpx.AsyncClient` transport); integration tests wire the real verifier into the app with overridden settings so provider signin/link/conflict flows run end-to-end against generated tokens. Mobile unit tests cover `providers.ts` error mapping and button visibility logic; end-to-end provider auth needs real credentials and a device/build (documented task).
- **Config/docs**: `.env.example` gains `GOOGLE_CLIENT_IDS`, `APPLE_CLIENT_IDS` (API) and `EXPO_PUBLIC_GOOGLE_WEB_CLIENT_ID` / `_IOS_` / `_ANDROID_` (mobile); README explains setup for each provider.

## Risks / Trade-offs

- [Apple/Google credentials and platform setup required for end-to-end] → API side fully testable with generated keys; mobile flow verified to the API boundary in dev builds; real-provider task documents credential steps and may remain blocked until accounts exist.
- [Apple omits email on return visits] → linked-subject lookup before email requirement; covered by tests.
- [JWKS endpoint outage or clock skew] → reject unverified tokens (fail closed), 30 s clock leeway, cached keys keep working until expiry.
- [No nonce from some native SDKs] → nonce optional; recommended where the SDK provides it (Google via auth-session); documented replay trade-off.
- [Two OAuth client-ID sets per platform] → settings accept lists; README documents which ID goes where; invalid audience yields 401 with a distinct detail logged server-side.

## Open Questions

- Which Google OAuth client IDs (iOS/Android/web) and Apple bundle/service IDs will be used for the hosted build? Answerable when credentials are created; no effect on specs or task order.
