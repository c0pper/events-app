# Spec Delta

## Purpose

Defines how the API verifies Apple and Google identity-provider ID tokens before trusting them for sign-in or account linking, how unconfigured and local-development modes are bounded, and how existing-account edge cases resolve.

## ADDED Requirements

### Requirement: Provider ID tokens are verified against published signing keys

For every provider sign-in and provider link request the API SHALL verify the supplied ID token against the provider's published JWKS for the requested provider (Google or Apple): the token MUST use an allowed asymmetric algorithm with a known key id, a valid signature, a matching issuer, an audience equal to one of the configured client IDs for that provider, and a non-expired lifetime. Tokens failing any check MUST be rejected with HTTP 401 and MUST NOT create, link or authenticate an account.

#### Scenario: Valid Google token signs in or links
- **WHEN** a request supplies a correctly signed, unexpired Google ID token whose issuer and audience match the configured values
- **THEN** the request proceeds with the token's subject and email as the provider identity

#### Scenario: Expired or wrongly signed token is rejected
- **WHEN** a token is expired, has a bad signature, or names an unknown issuer or audience
- **THEN** the API responds HTTP 401 and no account or link is created

#### Scenario: Unknown key id triggers one refresh
- **WHEN** the token names a key id not present in the cached JWKS
- **THEN** the verifier refreshes the provider keys once and, if the id is found, completes verification; otherwise it responds HTTP 401

### Requirement: Verified email is required from the provider

Provider sign-in and link SHALL accept the token's email only when the provider marks it verified (`email_verified` true, including the string form `"true"`). An unverified provider email MUST be rejected with HTTP 403.

#### Scenario: Unverified provider email is rejected
- **WHEN** a provider token has an unverified email claim
- **THEN** the API responds HTTP 403 and creates or links nothing

### Requirement: Returning Apple sign-in without an email resolves the linked account

Apple omits the `email` claim on subsequent authorizations. When a token without an email claim belongs to a subject already linked to an account, provider sign-in SHALL authenticate that existing account; when no account is linked, the API MUST reject the token (HTTP 401 or 403) rather than create an account.

#### Scenario: Returning Apple subject signs in without email claim
- **WHEN** an Apple ID token contains a known subject but no email claim
- **THEN** the linked account is signed in and a token pair is returned

#### Scenario: Unknown subject without email cannot create an account
- **WHEN** an Apple ID token has an unknown subject and no email claim
- **THEN** the request is rejected and no account is created

### Requirement: Nonce is checked when supplied

When the client supplies a nonce with the provider request, the verifier SHALL require the token's nonce claim to match it: a direct equality for Google and the hex-encoded SHA-256 of the supplied nonce for Apple. A mismatch MUST return HTTP 401. Requests without a nonce skip the nonce check.

#### Scenario: Matching nonce is accepted
- **WHEN** the client supplies a nonce and the Google token's nonce claim equals it
- **THEN** verification succeeds

#### Scenario: Mismatched nonce is rejected
- **WHEN** the client supplies a nonce that does not match the token's nonce claim (or Apple hash)
- **THEN** the API responds HTTP 401

### Requirement: Provider configuration and unverified mode are bounded by environment

The API SHALL select the unverified claim-decoding verifier only when explicitly enabled for local development. When `ENVIRONMENT=production`, settings MUST force that flag off and MUST fail validation unless at least one provider has configured client IDs. A provider with no configured client IDs MUST reject its tokens with HTTP 401.

#### Scenario: Production requires provider configuration
- **WHEN** production settings are constructed without any Google or Apple client IDs
- **THEN** settings validation fails

#### Scenario: Disabled stub returns service unavailable
- **WHEN** the unverified verifier is disabled and a provider token arrives without a real verifier enabled for that provider
- **THEN** the request is rejected without trusting claims

### Requirement: Provider sign-in and link semantics are preserved

Existing email-collision and linking rules SHALL continue to hold with the real verifier: signing in with a provider whose email matches an existing account returns HTTP 409 instructing sign-in and link; linking a provider to a signed-in account succeeds once and returns HTTP 409 when the subject or provider is already linked elsewhere; new provider users are created with a verified email and receive a token pair.

#### Scenario: Provider email collision returns 409
- **WHEN** a valid provider token carries an email already registered to another account and the subject is not linked
- **THEN** the API responds HTTP 409 and the caller must sign in and link

#### Scenario: Linking a provider to the current account
- **WHEN** a signed-in Consumer links a valid provider token whose subject is unlinked
- **THEN** the link is stored and subsequent provider sign-in for that subject signs in the same account
