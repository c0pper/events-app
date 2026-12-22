# Spec Delta

## Purpose

Defines the admin backoffice queues and moderation actions that control venue approvals, pending events, dedupe and ingestion items, Venue merges, primary Ticket Link selection, unpublishing and suspension, all audited.

## ADDED Requirements

### Requirement: Backoffice queues cover approvals, dedupe and ingestion operations

The admin backoffice SHALL present queues for pending Venue submissions and claims, pending Event approvals, pending dedupe review Source Listings from ingestion, and source sync runs with status, counters and errors plus a manual "run now" trigger. Each queue item SHALL open a detail view with the data needed to act.

#### Scenario: Pending queues list their items
- **WHEN** an admin opens the queues page
- **THEN** each pending venue/claim, pending event approval, pending dedupe listing and recent ingestion run appears with its key fields and status

#### Scenario: Manual ingestion run from the backoffice
- **WHEN** an admin triggers a run for a source from the ingestion queue
- **THEN** a queued run is created and the queue reflects its status on refresh

### Requirement: Moderation actions resolve items with reasons

Admins SHALL be able to approve, reject with a required reason, or edit-then-approve pending venue/claim and event items. Approving publishes or verifies the target according to ownership rules; rejecting stores the reason; every action MUST record an audit entry with actor, action and target.

#### Scenario: Reject with reason is stored and audited
- **WHEN** an admin rejects a pending Event with a reason
- **THEN** the Event stays unpublished with the reason visible to its manager and an audit entry records the rejection

#### Scenario: Edit-then-approve publishes the edited Event
- **WHEN** an admin edits fields of a pending Event and approves it
- **THEN** the saved values are stored, the Event becomes published (if minimum fields are met), and the action is audited

### Requirement: Admins can merge duplicate Venues and link Source Listings

The backoffice SHALL let an admin merge one Venue into another canonical Venue, moving its Events, Ticket Links, Source Listings, manager links and claims to the target, and SHALL expose the M2 dedupe actions to merge a pending Source Listing into a chosen Canonical Event or publish/reject it. Both operations MUST be audited.

#### Scenario: Merging a duplicate Venue moves its data
- **WHEN** an admin merges Venue A into Venue B
- **THEN** Venue A's Events, Ticket Links, Source Listings, managers and pending claims now reference Venue B and Venue A is no longer publicly listed

#### Scenario: Merging a Source Listing into an Event
- **WHEN** an admin merges a pending Source Listing into a chosen Canonical Event
- **THEN** the listing is linked to that Event, its Ticket Links are attached and the action is audited

### Requirement: Admins select the primary Ticket Link and control visibility

Admins SHALL be able to mark any Ticket Link of an Event as primary (updating the public CTA), unpublish an Event, and suspend or restore a Venue. A suspended Venue MUST hide its Events from public discovery until restored. All actions MUST be audited and reversible.

#### Scenario: Selecting a primary Ticket Link changes the public CTA
- **WHEN** an admin marks one of an Event's Ticket Links as primary
- **THEN** the public Event detail shows that link as the primary "Biglietti / Info" CTA

#### Scenario: Suspending a Venue hides its Events
- **WHEN** an admin suspends a Venue
- **THEN** the Venue's Events disappear from the public event list and detail until the Venue is restored

### Requirement: Moderation endpoints are admin-only and fully audited

All backoffice API endpoints SHALL require an authenticated admin role; non-admin callers MUST receive 401 or 403 and no change. Each moderation action MUST write an audit entry containing actor, action, target type/id and details.

#### Scenario: Non-admin is blocked from moderation endpoints
- **WHEN** an anonymous client or a Venue Manager calls a moderation endpoint
- **THEN** the API responds 401 or 403 and no state changes

#### Scenario: Audit entry exists for every moderation action
- **WHEN** any approve, reject, merge, primary-selection, unpublish or suspend action succeeds
- **THEN** the audit log contains an entry for that action with the acting admin
