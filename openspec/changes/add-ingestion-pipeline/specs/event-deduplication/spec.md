# Spec Delta

## Purpose

Defines how Source Listings are matched to Canonical Events, when a Canonical Event auto-publishes, how conflicting fields and Ticket Links merge, and how uncertain or incomplete records are resolved through the admin review queue.

## ADDED Requirements

### Requirement: Matching uses venue, start time and fuzzy title with confidence

The pipeline SHALL match a Source Listing against Canonical Events by venue identity, start datetime and fuzzy title similarity, producing a confidence score for each candidate. A high-confidence match SHALL merge automatically; ambiguous candidates MUST be queued for review; a listing with no candidate SHALL create a new Canonical Event candidate.

#### Scenario: Same venue, start and near-identical title merges
- **WHEN** a listing has the same venue and start datetime as an existing Event and a high title similarity
- **THEN** the listing merges into that Canonical Event and records the match confidence

#### Scenario: Same venue and start with different title goes to review
- **WHEN** a listing shares venue and start datetime with an existing Event but has a low or medium title similarity
- **THEN** the listing is left pending review rather than merged or published

#### Scenario: No candidate creates a new Event candidate
- **WHEN** no existing Event shares the venue and start datetime
- **THEN** a new Canonical Event candidate is created from the listing

### Requirement: Auto-publish requires complete minimum fields and high confidence

A Canonical Event SHALL auto-publish only when it has a title, a start datetime, a venue with a geocoded address or linked Venue, at least one Ticket Link or source URL, and a category, and all contributing merges are high confidence. Any missing minimum field or uncertain match MUST leave the listing pending in the review queue and invisible in default public results.

#### Scenario: Complete high-confidence listing is published
- **WHEN** a complete listing matches with high confidence (or creates a new candidate with no ambiguity)
- **THEN** its Canonical Event is published and appears in the public event list

#### Scenario: Missing ticket URL blocks publication
- **WHEN** a listing is otherwise complete but has no ticket or source URL
- **THEN** the listing stays pending review and no published Event appears in the public list

### Requirement: Venue Manager data wins conflicts and all Ticket Links are kept

When merging, field values written by an approved Venue Manager (or admin) SHALL take precedence over imported values; imports SHALL fill fields that are not authoritative. All Ticket Links contributed by merged listings MUST remain on the Canonical Event. The primary Ticket Link SHALL follow the order: Venue Manager link, then admin-selected primary, then official or manual source.

#### Scenario: Import does not overwrite manager-authored title
- **WHEN** a listing merges into an Event whose title was set by an approved Venue Manager and the import supplies a different title
- **THEN** the Event keeps the manager's title while empty fields are filled from the import

#### Scenario: All source links remain with one primary
- **WHEN** two source listings with different URLs merge into one Canonical Event
- **THEN** both Ticket Links are attached and exactly one is marked primary according to precedence

### Requirement: Imported lifecycle changes update Canonical Events

A later source update reporting cancelled, postponed, sold out or ended SHALL update the merged Canonical Event status unless the field is owned by authoritative Venue Manager or admin data. Cancelled or postponed Events remain on detail with their badge but disappear from default upcoming lists.

#### Scenario: Source reports cancellation
- **WHEN** an imported update for a merged listing reports the event cancelled
- **THEN** the Canonical Event status becomes cancelled, it is hidden from the default public list and its detail shows the cancelled status

#### Scenario: Manager status wins over import
- **WHEN** a Venue Manager has explicitly set the event status and a later import reports a different status
- **THEN** the Event keeps the manager-owned status

### Requirement: Admins resolve review items with audit logging

An authenticated admin SHALL be able to approve a pending listing (publish it, creating or merging into its Canonical Event), reject it, merge it into a chosen existing Canonical Event, or create a new Event from it. Every action MUST be recorded in the audit log with actor, action and target.

#### Scenario: Approving a pending listing publishes it
- **WHEN** an admin approves a complete pending listing
- **THEN** it becomes published or merged into a published Canonical Event and is visible to the public API

#### Scenario: Merging into a chosen Event
- **WHEN** an admin merges a pending listing into an existing Canonical Event
- **THEN** the listing links to that Event, its Ticket Links are attached and the listing is no longer pending

#### Scenario: Rejecting a listing is audited
- **WHEN** an admin rejects a pending listing
- **THEN** the listing is marked rejected, stays out of public results, and an audit entry records the rejection
