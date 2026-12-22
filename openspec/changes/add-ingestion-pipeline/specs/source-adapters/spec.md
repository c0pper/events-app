# Spec Delta

## Purpose

Defines the per-source retrieval and normalization contract that turns TicketOne, Eventbrite and manual admin submissions into Source Listings with the fields required for the publish gate.

## ADDED Requirements

### Requirement: Adapters follow a common fetch and normalization contract

Each source SHALL be implemented as an adapter that fetches raw records and produces a normalized Source Listing (source, external id, title, start and end datetime, venue name and address, city, category, price, image reference, source and ticket URLs) through a shared normalization step. Adding a source MUST NOT require changes to the dedupe, publish or review logic.

#### Scenario: Adapter fixture normalizes to a Source Listing
- **WHEN** an adapter's recorded fixture payload is passed through the contract
- **THEN** a normalized record with all mapped fields is produced and the coverage contract test passes

#### Scenario: New source reuses shared pipeline
- **WHEN** a new adapter implementation is registered
- **THEN** its records flow through the same normalization, dedupe and publish code without adapter-specific branching in those modules

### Requirement: Official APIs or feeds are preferred over scraping

TicketOne and Eventbrite adapters SHALL use an official API or feed when one is available and permitted for Campania content; fallback retrieval MUST only be used when no official method exists and MUST be polite and rate-limited in line with ADR 0003. Each adapter MUST declare its access mode (official API, permitted fallback, or disabled with reason).

#### Scenario: Adapter reports its access mode
- **WHEN** an adapter is configured for ingestion
- **THEN** its declared access mode is official API, permitted fallback or disabled with a documented reason

#### Scenario: Disabled adapter is skipped cleanly
- **WHEN** a source adapter is disabled because no permitted access exists
- **THEN** runs skip that source and other sources still ingest normally

### Requirement: Normalization handles Europe/Rome times and required fields

Normalization SHALL interpret source timestamps in Europe/Rome (including daylight-saving boundaries) and MUST record missing mandatory fields (title, start datetime, venue name/address, category) so the publish gate can decide rather than failing the run. Price data SHALL map to `free` or `paid` with optional min/max.

#### Scenario: Daylight-saving boundary is converted correctly
- **WHEN** a source timestamp falls on each side of the Europe/Rome DST change
- **THEN** normalized start datetimes represent the correct UTC instants for the local times

#### Scenario: Missing mandatory field is recorded, not fatal
- **WHEN** a source record has no ticket or source URL or lacks a category
- **THEN** the normalization completes and the record is retained with the missing field visible to the publish gate and review queue

### Requirement: Missing venue coordinates are geocoded and failures flagged

When a normalized Source Listing carries venue address details without coordinates, the pipeline SHALL geocode the venue through the Mapbox boundary. A successful hit SHALL store coordinates on the linked Venue; a miss, out-of-region hit or error MUST flag the record for review rather than dropping it.

#### Scenario: Successful geocoding links coordinate-bearing Venue
- **WHEN** a normalized Source Listing has an address and the geocoder returns in-region coordinates
- **THEN** the Venue linked to the listing carries those coordinates

#### Scenario: Geocoding failure flags the record for review
- **WHEN** the geocoder returns no hit or fails for a listing's venue address
- **THEN** the record is marked pending review with a geocoding review reason

### Requirement: Manual admin submissions use the same normalization path

The API SHALL expose an admin endpoint accepting a manual event submission (event fields, venue details, ticket/source URL) that creates a Source Listing and runs it through the same normalization, geocoding, dedupe and publish gate as external adapters.

#### Scenario: Admin manual submission enters the pipeline
- **WHEN** an authenticated admin submits a complete manual listing
- **THEN** a manual Source Listing is created, normalized, matched and either published or queued for review under the same rules as imported listings
