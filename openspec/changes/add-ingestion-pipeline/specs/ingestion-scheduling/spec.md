# Spec Delta

## Purpose

Defines when and how ingestion runs execute, how raw source payloads are stored idempotently, and how run status, counters and errors are recorded and exposed to admins.

## ADDED Requirements

### Requirement: Ingestion runs every six hours and can be triggered on demand

The worker SHALL schedule an ingestion run for every enabled source at least every six hours and SHALL allow an authenticated admin to queue an immediate run for one source or all sources through the API. Triggering a run MUST return without waiting for ingestion to finish and the queued run MUST be processed by the worker.

#### Scenario: Scheduled run is enqueued when due
- **WHEN** the worker scheduler ticks and no run has been queued or completed for an enabled source within the last six hours
- **THEN** a scheduled run for that source is created and processed by the worker

#### Scenario: Admin triggers a run now
- **WHEN** an authenticated admin posts a run request for a source
- **THEN** the API responds HTTP 202 with a run identifier in queued state and the worker picks it up and completes it

#### Scenario: Non-admin cannot trigger runs
- **WHEN** an anonymous client or a Consumer posts to the run-now endpoint
- **THEN** the API responds HTTP 401 or 403 and no run is created

### Requirement: Ingestion is idempotent per source record

Each fetched record SHALL be stored on a Source Listing keyed by (source, external_id). Re-ingesting the same source record MUST update the existing Source Listing and its raw payload instead of creating another Source Listing, Canonical Event or duplicate Ticket Link.

#### Scenario: Re-ingesting the same payload creates no duplicates
- **WHEN** the same source payload is ingested twice in separate runs
- **THEN** exactly one Source Listing exists for that source and external id, with stable identifier, and no duplicate Event or Ticket Link is created

#### Scenario: Updated payload refreshes the existing listing
- **WHEN** a later run fetches the same external id with a changed title or start time
- **THEN** the existing Source Listing's fields and raw payload are updated in place

### Requirement: Runs record status, counters and per-source errors

Every run SHALL record its trigger, timestamps, overall status and per-source counters for fetched, normalized, published, pending-review, merged and failed records. Fetch and normalization failures MUST be stored with source, stage, external id when known, and message, and MUST NOT abort other sources in the same run.

#### Scenario: One failing source does not stop the others
- **WHEN** one adapter fails to fetch during a run that also includes a working source
- **THEN** the run completes with the working source's records processed and the failure recorded as an error for the failing source

#### Scenario: Admin inspects run details
- **WHEN** an admin requests a run's details
- **THEN** the response includes status, counters and the stored error entries for that run

### Requirement: Raw payloads are retained for replay

The raw payload returned by a source adapter SHALL be stored on the Source Listing so a record can be re-normalized or replayed without fetching from the source again.

#### Scenario: Raw payload is persisted
- **WHEN** a record is ingested from a source adapter
- **THEN** the Source Listing stores the raw payload and re-running normalization from that stored payload produces the same normalized fields
