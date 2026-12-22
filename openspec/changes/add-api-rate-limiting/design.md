# Design

## Context

The FastAPI app (`services/api`) exposes authentication routes in `routers/auth.py`, anonymous public routes in `routers/events.py`, authenticated Consumer routes in `routers/me.py` and admin routes in `routers/admin.py`. There is no throttling anywhere today. Tests run against real Postgres via an `httpx.ASGITransport` client with dependency overrides in `tests/conftest.py`. Production settings are validated in `core/config.py` (ADR 0010 wants the API publicly hosted soon).

## Goals / Non-Goals

**Goals:**
- Enforce configurable sliding-window limits on auth and anonymous public endpoints before side effects.
- Uniform, enumeration-safe 429 responses with `Retry-After`.
- Deterministic tests with an injectable clock (no real sleeps).
- Minimal dependency footprint and a replaceable storage seam.

**Non-Goals:**
- WAF/DDoS protection, bot detection, CAPTCHA.
- Limiting authenticated `/me` or admin endpoints (they require a valid token already).
- Shared/distributed storage in this change (seam only).

## Decisions

- **In-process sliding-window log per bucket key** behind a `RateLimitStore` protocol (`check(bucket, key, limit, window) -> Decision(allowed, retry_after_s)`). A monotonic clock is injectable for tests. Simpler than token buckets to reason about exact windows and `Retry-After`. Alternative: `slowapi`/limits library — adds a dependency and globals; a ~60-line store is sufficient and testable.
- **Storage seam only**: default `InMemoryRateLimitStore` (asyncio-locked dict). A Redis/DB store implements the same protocol later for multi-instance hosting; limits are per process until then and documented as such.
- **Identity**: key = bucket name + client IP; account-scoped auth buckets add the lowercased submitted email. Client IP = `request.client.host`; only when `RATE_LIMIT_TRUST_PROXY=true` honour the first `X-Forwarded-For` hop. Separate IP-only and IP+email buckets for sign-in and password-reset request so one IP cannot hammer many accounts while one account is still protected behind NAT.
- **Wiring**: an ASGI/route dependency for IP-bucket endpoints (public list/detail/click, and auth endpoints where the IP bucket is enough) plus explicit checks inside auth handlers after body validation for email-keyed buckets. Auth handlers call `limiter.check(...)` as their first statement after parsing, before any DB access, password check or email send. This avoids reading/parsing the request body twice in dependencies.
- **Endpoints covered**:
  - IP buckets: `POST /auth/signup`, `POST /auth/signin`, `POST /auth/refresh`, `POST /auth/verify-email`, `POST /auth/password-reset/request`, `POST /auth/password-reset/confirm`, `POST /auth/verification-email/request` (arrives with the email-delivery change), `POST /auth/provider/signin`, `POST /auth/provider/link`.
  - Account buckets (IP + normalised email): sign-in, password-reset request, verification-email resend.
  - Public: `GET /events`, `GET /events/{id}`, `POST /events/{ticket_link_id}/click`.
- **Defaults** (settings, each with count + window; 0 disables): signup 5/10 min per IP; sign-in 10/15 min per IP+email and 30/15 min per IP; refresh 60/15 min per IP; verify-email 10/15 min per IP; reset request 3/h per email and 10/h per IP; reset confirm 10/15 min per IP; provider signin/link 30/15 min per IP; public list/detail 120/min per IP; click 60/min per IP. Tunable via env (`RATE_LIMIT_*`).
- **Response**: `HTTPException(429, detail="Troppo traffico. Riprova tra qualche istante.", headers={"Retry-After": str(seconds)})` with `seconds = max(1, ceil(retry_after))`. Same detail for known/unknown emails.
- **Failure mode**: store errors fail open (log warning, allow) so a limiter bug does not take auth down; the in-memory store cannot fail in practice.

## Risks / Trade-offs

- Per-process limits multiply by worker/instance count in multi-instance hosting → keep conservative defaults, document the limitation, add shared-store implementation when the hosting topology needs it.
- NAT/carrier sharing → account-scoped buckets still protect individual accounts; IP-only limits are set generous enough for shared exits.
- Test flakiness from wall-clock windows → injectable clock; tests advance it manually.
- Forged `X-Forwarded-For` → only trusted when `RATE_LIMIT_TRUST_PROXY` is explicitly enabled for a deployment behind a known proxy.

## Migration Plan

Additive behaviour with settings defaults enabled; no schema or client changes. Rollback by reverting the commit (or setting all limit groups to 0 via environment) if unexpected 429s appear in the hosted environment.
