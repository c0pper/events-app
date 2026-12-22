# Spec Delta

## Purpose

Protects authentication and anonymous public API endpoints from brute force, mail flooding and scraping by limiting request rates per client and rejecting excess requests before any side effect occurs.

## ADDED Requirements

### Requirement: Authentication endpoints are rate limited per client

The API SHALL enforce configurable per-client request limits on all authentication endpoints: signup, email verification, verification-email resend, sign-in, token refresh, password-reset request and confirm, provider sign-in and provider link. Limit buckets SHALL be scoped by client IP, and account-scoped operations (sign-in, password-reset request, verification resend) SHALL also key on the submitted email address.

#### Scenario: Sign-in brute force is throttled
- **WHEN** a client submits more sign-in attempts for one account than the configured limit within the window
- **THEN** the API responds HTTP 429 with a `Retry-After` header and does not verify the password or issue tokens

#### Scenario: Signup flooding is throttled
- **WHEN** a client submits more signup requests than the configured limit within the window
- **THEN** the API responds HTTP 429 and creates no account

### Requirement: Anonymous public endpoints are rate limited per client

The event list, event detail and outbound Ticket Link click recording endpoints SHALL enforce configurable per-client limits scoped by client IP. Over-limit requests MUST be rejected with HTTP 429 and a `Retry-After` header and MUST NOT record an outbound click or otherwise change stored data.

#### Scenario: Public read scraping is throttled
- **WHEN** a client requests the event list or an event detail more often than the configured limit within the window
- **THEN** the API responds HTTP 429 with a `Retry-After` header and returns no event payload

#### Scenario: Outbound click flooding does not inflate counts
- **WHEN** a client posts to the click endpoint more often than the configured limit within the window
- **THEN** the API responds HTTP 429 and the stored outbound click aggregate is unchanged by the rejected requests

### Requirement: Rejections run before side effects

The limiter MUST evaluate a request before the endpoint performs any observable side effect: sending an email, creating an account, issuing or rotating tokens, checking a password, or recording an outbound click.

#### Scenario: Over-limit password-reset request sends no email
- **WHEN** a client exceeds the password-reset request limit within the window
- **THEN** the API responds HTTP 429 and the email sender receives no message

#### Scenario: Over-limit verification resend sends no email
- **WHEN** a client exceeds the verification-email resend limit within the window
- **THEN** the API responds HTTP 429 and the email sender receives no message

### Requirement: Rate limit responses do not leak account existence

Rate-limited responses MUST use the same status code, body and headers regardless of whether the submitted email address belongs to a registered Consumer.

#### Scenario: Unknown and known emails get identical throttling
- **WHEN** the sign-in or password-reset request limit is exceeded for an unknown email and for a registered email
- **THEN** both responses have status 429, the same detail body and a `Retry-After` header

### Requirement: Limits and buckets are configurable

Each limit group SHALL be configurable through application settings with a window and a request count; a limit value of zero disables that group. Client identification MUST use the direct connection IP unless trusted proxy headers are explicitly enabled in settings.

#### Scenario: Disabled group is unlimited
- **WHEN** a limit group is configured to zero
- **THEN** requests to that group are never rejected with 429

#### Scenario: Forwarded headers ignored by default
- **WHEN** a client sends a forged `X-Forwarded-For` header and trusted proxies are not enabled
- **THEN** the limiter keys on the direct connection IP and the forged header does not bypass the limit
