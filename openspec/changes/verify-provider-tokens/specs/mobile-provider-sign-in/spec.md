# Spec Delta

## Purpose

Defines how the mobile app offers Apple and Google sign-in, hands provider tokens to the API, handles provider errors and guides Consumers whose provider email already matches an existing account.

## ADDED Requirements

### Requirement: Account modal offers Apple and Google sign-in

The signed-out account modal SHALL offer "Continua con Apple" on iOS and "Continua con Google" on iOS and Android. Activating one SHALL complete the native/OS authorization flow, send the resulting ID token (with the nonce when one is used) to the provider sign-in endpoint, and on success persist the returned session exactly like email/password sign-in.

#### Scenario: Google sign-in succeeds
- **WHEN** the Consumer completes Google authorization in the account modal
- **THEN** the app posts the ID token to provider sign-in, stores the returned session, and shows the signed-in account area

#### Scenario: Apple sign-in succeeds on iOS
- **WHEN** the Consumer completes Sign in with Apple on iOS
- **THEN** the app posts the identity token to provider sign-in and shows the signed-in account area

#### Scenario: Apple button hidden on Android
- **WHEN** the account modal is shown on Android
- **THEN** only the Google and email/password options are offered

### Requirement: Cancelled or failed provider authorization is safe

Cancelling the OS provider sheet SHALL leave the Consumer signed out with no error banner. Provider errors SHALL be shown in Italian without losing the entered email or password; an unverified provider email error (HTTP 403) and an invalid token error (HTTP 401) MUST be explained distinctly.

#### Scenario: User cancels the provider sheet
- **WHEN** the Consumer dismisses the Apple or Google authorization sheet
- **THEN** the account modal remains signed out and shows no error

#### Scenario: Provider email not verified is explained
- **WHEN** provider sign-in returns HTTP 403 for an unverified provider email
- **THEN** the modal shows that the provider email is not verified

### Requirement: Email collision guides sign-in then link

When provider sign-in returns HTTP 409 because the provider email already belongs to an account, the app SHALL explain that the Consumer must sign in with the existing method and then link the provider, and SHALL offer a link action in the signed-in account area that completes provider link with a fresh provider token.

#### Scenario: Existing email account is guided to link
- **WHEN** Google sign-in returns HTTP 409 for an existing email account
- **THEN** the modal instructs the Consumer to sign in and then link Google, without creating a second account

#### Scenario: Linking Google from the signed-in account area
- **WHEN** a signed-in Consumer activates the link-provider action and completes Google authorization
- **THEN** the app posts the ID token to provider link and shows that the provider is linked

### Requirement: Linked provider sign-in persists across restarts

After a successful provider sign-in or link, the session SHALL be stored securely like email/password sessions and restored on a cold app start; signing out SHALL clear it for all methods.

#### Scenario: Provider session survives relaunch
- **WHEN** the Consumer signs in with Google, closes the app and relaunches it
- **THEN** the account area shows the signed-in state without re-authenticating
