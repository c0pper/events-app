# Spec Delta

## Purpose

Defines how the API sends account verification and password-reset emails with working app links, handles verification-email resend requests generically, and requires real email configuration in production.

## ADDED Requirements

### Requirement: Verification and password-reset emails are delivered through the configured transport

The API SHALL send account verification and password-reset emails through the configured email transport (SMTP in deployed environments; console logging allowed locally). Each message MUST have an Italian subject, a plain-text body and an HTML body, and MUST contain an app deep link carrying the purpose-bound token: `eventsmobile://verify-email?token=...` (24 h validity) or `eventsmobile://reset-password?token=...` (1 h validity).

#### Scenario: Signup sends a verification email with an app link
- **WHEN** a Consumer signs up with email and password
- **THEN** an email is sent to that address with an `eventsmobile://verify-email?token=...` link whose token verifies the account

#### Scenario: Password reset request sends a reset email with an app link
- **WHEN** a password reset is requested for a registered email address
- **THEN** an email is sent to that address with an `eventsmobile://reset-password?token=...` link whose token sets a new password

### Requirement: Verification-email resend is generic and side-effect limited

`POST /api/v1/auth/verification-email/request` SHALL accept an email address and always return the same generic confirmation. It MUST send a verification email only when an account exists for the address, is not yet verified and has a password; the response MUST NOT reveal whether the address is registered or already verified.

#### Scenario: Unverified account receives a new verification email
- **WHEN** a resend is requested for a registered, unverified password account
- **THEN** the API returns the generic confirmation and the email sender receives a new verification email for that address

#### Scenario: Unknown or already verified addresses get the same response without email
- **WHEN** a resend is requested for an unknown address and for an already verified address
- **THEN** both return the same generic confirmation and the email sender receives no message

### Requirement: Password reset confirms email ownership

Completing a password reset with a valid, unexpired reset token SHALL set the new password, invalidate all previously issued tokens for the account, and mark the account's email address as verified. An invalid, expired, wrong-purpose or already invalidated token MUST be rejected with HTTP 401 and change nothing.

#### Scenario: Unverified account resets its password and becomes verified
- **WHEN** an account that has never verified its email confirms a password reset with a valid reset token
- **THEN** the new password signs in successfully, the email address is marked verified, and tokens issued before the reset are rejected

#### Scenario: Reused or wrong-purpose token is rejected
- **WHEN** a reset token is submitted a second time, or a refresh/verification token is submitted as a reset token
- **THEN** the API responds HTTP 401 and the password hash is unchanged

### Requirement: Production requires real email transport configuration

When `ENVIRONMENT=production`, the API SHALL refuse to start unless the outgoing email transport settings (SMTP host and sender address) are configured, so verification and reset tokens are never only written to logs in production.

#### Scenario: Production settings without email transport are rejected
- **WHEN** settings are constructed with `ENVIRONMENT=production` and no SMTP host or sender address
- **THEN** settings validation fails with a clear error

#### Scenario: Production settings with email transport are accepted
- **WHEN** settings are constructed with `ENVIRONMENT=production`, an explicit secret key, a non-default secret and SMTP host and sender address
- **THEN** settings validate successfully
