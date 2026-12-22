# Spec Delta

## Purpose

Defines the Venue Manager web portal workflows: role-aware sign-in, Venue profiles with Mapbox address search and manual pin adjustment, Event forms with lifecycle actions and image upload, and the status dashboard.

## ADDED Requirements

### Requirement: Venue Manager portal uses shared accounts with role-aware access

The web portal SHALL authenticate Venue Managers with the same accounts as the mobile app (email+password, Apple, Google) and SHALL restrict manager screens to accounts that are acting as Venue Managers; Consumer accounts are not shown manager routes and admin routes are only available to admins.

#### Scenario: Consumer account is denied manager screens
- **WHEN** a signed-in Consumer without manager status opens a manager route
- **THEN** the portal shows an access message and no manager forms

#### Scenario: Manager signs in with the same account as mobile
- **WHEN** a Venue Manager signs in with email/password, Google or Apple on the portal
- **THEN** the session is established and the manager dashboard opens

### Requirement: Venue forms use Mapbox address search with a manual pin override

The Venue create/edit form SHALL offer address search and lookup through Mapbox (using the public browser token) that fills address and coordinates, display the Venue on a map, and allow the manager to adjust the pin manually. The manually placed pin MUST be saved instead of the geocoded coordinates.

#### Scenario: Selecting an address fills coordinates
- **WHEN** the manager selects a Mapbox address suggestion in the Venue form
- **THEN** the address fields and latitude/longitude are populated and shown on the map

#### Scenario: Dragging the pin overrides coordinates
- **WHEN** the manager adjusts the map pin and saves the Venue
- **THEN** the stored coordinates equal the manually placed pin

### Requirement: Managers create and edit Events with lifecycle actions

The portal SHALL provide a quick-add form and a full Event form (title, category, start/end datetime in Europe/Rome, Venue, price type and amounts, lineup/detail, Ticket Links, image) with validation for required publish fields. It SHALL offer lifecycle actions edit, cancel, postpone, sold-out and ended. For an approved Venue the changes MUST publish immediately and be audited; for a Venue pending approval, Events MUST stay unpublished until approval.

#### Scenario: Approved Venue Event publishes immediately
- **WHEN** a manager of a verified Venue creates or edits an Event
- **THEN** the Event is visible in the public events API immediately and an audit entry records the action

#### Scenario: Pending Venue Event is not public
- **WHEN** a manager of a pending Venue creates an Event
- **THEN** the Event is stored unpublished with pending approval state and does not appear in the public events API

#### Scenario: Cancel hides the Event from default results
- **WHEN** a manager cancels an Event
- **THEN** the Event status is cancelled, it disappears from the default public list and its detail shows the cancelled badge

### Requirement: Event images upload through presigned storage

The Event form SHALL allow a manager to upload one image (JPEG, PNG or WebP) through the API presigned upload flow and attach the returned object key to the Event, showing a preview; unsupported types or failed uploads MUST show an Italian error and leave the Event unchanged.

#### Scenario: Manager uploads and attaches an image
- **WHEN** the manager selects a valid image in the Event form
- **THEN** the image is uploaded to object storage and the Event stores the object key with a public image URL

#### Scenario: Unsupported image is rejected
- **WHEN** the manager selects an unsupported file type
- **THEN** the portal shows an error and no object key is attached

### Requirement: Dashboard shows submission, claim and Event statuses

The manager dashboard SHALL list the account's Venues, claims/submissions and Events with their statuses (pending, approved, rejected with reason, unpublished, published) and Event lifecycle status.

#### Scenario: Pending claim with reason is visible
- **WHEN** a manager opens the dashboard after a rejection
- **THEN** the claim appears with rejected status and the admin's reason
