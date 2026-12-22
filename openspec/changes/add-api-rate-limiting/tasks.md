# Tasks

## 1. Limiter core and configuration

- [ ] 1.1 Add rate-limit settings for each endpoint group (count + window, 0 disables) and `RATE_LIMIT_TRUST_PROXY` to `core/config.py` with defaults from design.md; verify startup with defaults and with all limits set to 0.
- [ ] 1.2 Implement the `RateLimitStore` protocol and `InMemoryRateLimitStore` sliding-window limiter in `core/ratelimit.py` with an injectable clock; verify unit tests cover allow, reject, `Retry-After` calculation, window expiry and key isolation.
- [ ] 1.3 Add the 429 response helper (Italian detail, `Retry-After` header) and client-identity resolver (direct IP; first `X-Forwarded-For` hop only when trusted-proxy setting is on); verify unit tests cover forged headers with the setting off.
- [ ] 1.4 Document the limit groups, defaults and env variables in `services/api/README.md` and `.env.example`; verify the documented variable names match the settings.

## 2. Authentication endpoints

- [ ] 2.1 Apply IP-bucket limits to signup, refresh, verify-email, reset confirm, provider sign-in/link and sign-in before any DB or side effect; verify integration tests get 429 + `Retry-After` once over limit and normal responses under limit.
- [ ] 2.2 Apply account-scoped buckets (IP + normalised email) to sign-in and password-reset request; verify integration tests show 429 for the same email while another email from the same client still works.
- [ ] 2.3 Verify over-limit signup, password-reset request and (when present) verification resend never call the email sender or create/modify accounts (CaptureEmailSender stays empty, no user row); verify sign-in 429 does not verify the password or issue tokens.
- [ ] 2.4 Verify 429 responses for a known and an unknown email are identical in status, body and headers (enumeration-safety test).

## 3. Anonymous public endpoints

- [ ] 3.1 Apply IP-bucket limits to `GET /events`, `GET /events/{id}` and `POST /events/{ticket_link_id}/click`; verify integration tests get 429 after the configured count and normal payloads below it.
- [ ] 3.2 Verify an over-limit click request does not increase `outbound_click_aggregates`; verify an over-limit event list returns no event payload.
- [ ] 3.3 Verify all existing API tests still pass unchanged with default limits (`uv run pytest -q`).

## 4. Final verification

- [ ] 4.1 Run `uv run ruff check .` and `uv run pytest -q` in `services/api`; verify both pass with zero failures and no skipped tests.
- [ ] 4.2 Update the "Rate limiting" item in `.scratch/m1/map.md` to done with the commit reference; verify the file no longer lists it as a remaining gap.
