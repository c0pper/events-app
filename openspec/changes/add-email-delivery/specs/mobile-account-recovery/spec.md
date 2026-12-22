# Spec Delta

## Purpose

Defines how the mobile app lets Consumers verify their email from a link, resend the verification email, request a password reset and set a new password from a reset link.

## ADDED Requirements

### Requirement: Verification email links complete in the app

Opening an `eventsmobile://verify-email?token=...` link, whether the app is cold-started or already running, SHALL submit the token to the verification endpoint. A valid token SHALL sign the Consumer in and persist the session; an invalid or expired token SHALL show an Italian error and offer to resend the verification email.

#### Scenario: Valid verification link signs the Consumer in
- **WHEN** the app receives `eventsmobile://verify-email?token=<valid>` from a cold start or the background
- **THEN** the token is verified, the session is stored, and the account area shows the signed-in state

#### Scenario: Expired verification link offers resend
- **WHEN** the app receives a verification link whose token is expired or malformed
- **THEN** an Italian error explains the link is no longer valid and a resend action is shown

### Requirement: Consumers can request a password reset from sign-in

The sign-in view SHALL offer a forgot-password action that invites the Consumer to enter their email, calls the password-reset request endpoint, and shows the generic Italian confirmation without revealing whether the address is registered.

#### Scenario: Forgot-password request shows generic confirmation
- **WHEN** the Consumer submits an email in the forgot-password view
- **THEN** the app sends the reset request and shows the generic confirmation message

### Requirement: Reset links open a new-password form

Opening an `eventsmobile://reset-password?token=...` link SHALL show a reset form that accepts a new password, validates the same minimum length as the API, submits token and password, and on success shows a confirmation and returns to sign-in with the new password available.

#### Scenario: Reset link leads to successful password change
- **WHEN** the app receives `eventsmobile://reset-password?token=<valid>` and the Consumer submits a valid new password
- **THEN** the reset is confirmed, a success message is shown, and the sign-in form is presented

#### Scenario: Invalid or expired reset token shows an error
- **WHEN** the Consumer submits a new password with an invalid or expired reset token
- **THEN** an Italian error states the link is not valid or has expired and the Consumer can request a new email

### Requirement: Unverified accounts can request a new verification email

When sign-in fails because the email address is not verified, the app SHALL show the unverified message together with an action that requests a new verification email for that address and confirms generically.

#### Scenario: Resend verification from the unverified sign-in state
- **WHEN** sign-in returns the email-not-verified error and the Consumer taps resend
- **THEN** the app calls the verification-email resend endpoint and shows the generic confirmation

### Requirement: Recovery flows are available while signed out

Verification-link, forgot-password and reset-link handling SHALL work with no active session and MUST NOT expose or alter another account's data on the device.

#### Scenario: Reset flow works signed out
- **WHEN** the app is signed out and receives a reset link
- **THEN** the reset form opens above the sign-in view without creating a session until the reset succeeds
