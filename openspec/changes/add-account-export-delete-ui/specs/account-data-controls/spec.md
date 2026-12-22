# Spec Delta

## Purpose

Defines how a signed-in Consumer exports their account data and deletes their account from the mobile account area, including confirmation, local session cleanup and failure handling.

## ADDED Requirements

### Requirement: Signed-in Consumers can export their account data

The signed-in account area SHALL offer an export action that requests the account export from the API and presents the returned data (account profile, Saved Event ids, Followed Venue ids) to the Consumer, including a system share action for the JSON payload. The action SHALL show a loading state while the request runs and, on failure, keep the session intact and show an Italian error with the option to retry.

#### Scenario: Export shows the Consumer's data and can be shared
- **WHEN** a signed-in Consumer taps the export action
- **THEN** the app requests the account export, displays a summary of it, and offers sharing the JSON through the system share sheet

#### Scenario: Export failure keeps the session
- **WHEN** the export request fails with a network or API error
- **THEN** an Italian error is shown, the Consumer stays signed in, and the action can be retried

### Requirement: Account deletion requires explicit confirmation

The signed-in account area SHALL offer a delete-account action. Tapping it MUST show a confirmation dialog stating that deletion is irreversible and removing saved/followed data, with a cancel choice and a destructive confirm choice; cancelling MUST send no request and leave the account unchanged.

#### Scenario: Cancelling the delete dialog changes nothing
- **WHEN** the Consumer opens the delete-account confirmation and chooses cancel
- **THEN** no delete request is sent and the account, session and lists are unchanged

#### Scenario: Confirming deletes the account and signs out
- **WHEN** the Consumer confirms deletion and the API accepts `DELETE /api/v1/me`
- **THEN** the app clears the stored session, resets saved and followed state in the map screen, shows the signed-out account form, and the account's former tokens are rejected by the API

### Requirement: Deletion failure keeps the Consumer signed in

When the account deletion request fails, the app SHALL keep the session and local data intact, show an Italian error, and present the signed-in account area again so the Consumer can retry or cancel.

#### Scenario: Failed deletion leaves the session intact
- **WHEN** the delete request fails with a network or API error
- **THEN** the Consumer remains signed in, saved and followed state is preserved, and an Italian error is displayed

### Requirement: Export and delete controls are hidden while signed out

The signed-out account form SHALL NOT show export or delete-account controls.

#### Scenario: Signed-out account modal has no data controls
- **WHEN** the account modal opens with no active session
- **THEN** neither the export nor the delete-account action is rendered
