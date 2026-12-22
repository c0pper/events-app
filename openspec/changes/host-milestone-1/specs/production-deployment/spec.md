# Spec Delta

## Purpose

Defines the hosted M1 deployment contract: hardened production configuration, persistent managed data services, automatic migrations and admin bootstrap, a repeatable deploy and rollback path, and a release mobile build verified on devices.

## ADDED Requirements

### Requirement: Production settings are hardened and fail fast

When the API runs with `ENVIRONMENT=production` it MUST refuse to start if any required production setting is missing or unsafe: the default development secret key, unverified provider-token acceptance, the database connection, object-storage credentials, the Mapbox token, outgoing email transport and provider client IDs (for providers shipped by then). Misconfiguration MUST surface as a startup/validation error, not a silent fallback.

#### Scenario: Default secret is rejected in production
- **WHEN** settings are constructed with `ENVIRONMENT=production` and the default development secret key
- **THEN** validation fails with a clear error

#### Scenario: Missing required production dependency fails validation
- **WHEN** settings are constructed for production with a valid secret but without the required storage, email or provider configuration
- **THEN** validation fails with a clear error before the server starts

### Requirement: Hosted data services persist across deploys

The hosted M1 environment SHALL use managed Postgres with PostGIS for relational and geographic data and S3-compatible object storage for event images. Stored records and uploaded images MUST survive API restarts and redeployments, and public image URLs MUST be reachable over HTTPS without credentials.

#### Scenario: Data survives a redeploy
- **WHEN** an admin creates a Venue and an Event through the hosted API and the API is redeployed
- **THEN** the public event list and detail still return the Event with its Venue coordinates

#### Scenario: Uploaded images remain public over HTTPS
- **WHEN** an event image is uploaded and attached, then the API is redeployed
- **THEN** the public `image_url` remains an HTTPS URL that returns the image bytes anonymously

### Requirement: Deploy applies migrations and admin bootstrap automatically

Each deployment SHALL apply all Alembic migrations to head before the API serves traffic and SHALL ensure an admin account exists through an idempotent seed run. In production the seed MUST NOT create the demo Consumer account with a known password. Re-running the seed MUST NOT duplicate Venues, Events or Ticket Links.

#### Scenario: Fresh deployment migrates and bootstraps
- **WHEN** the API is deployed against an empty database
- **THEN** migrations run to head, the admin account exists, and no demo Consumer account is created

#### Scenario: Repeated deployment is idempotent
- **WHEN** the same deployment/seed runs a second time
- **THEN** migrations are no-ops, the admin is reused, and no duplicate records are created

### Requirement: Hosted API serves M1 flows over HTTPS

The hosted API SHALL be reachable only through an HTTPS base URL, SHALL answer its health endpoint with HTTP 200 when serving, and SHALL serve the M1 flows end to end: public event list/detail, anonymous outbound click counting, signup/email verification/sign-in, save/unsave Event, follow/unfollow Venue, account export and account deletion, and the admin write endpoints. CORS SHALL allow only configured origins.

#### Scenario: Anonymous discovery works on the hosted API
- **WHEN** an unauthenticated client requests the event list and an event detail over the hosted base URL
- **THEN** the responses are HTTP 200 with seeded/admin-created Events, venue coordinates and Ticket Links

#### Scenario: Registered Consumer flow works on the hosted API
- **WHEN** a Consumer signs up, verifies the email, signs in, saves an Event, follows a Venue, exports and deletes the account on the hosted API
- **THEN** each step succeeds, the export contains the saved/followed ids, and the old token is rejected after deletion

### Requirement: Deployments and rollbacks are repeatable

A deployment SHALL be reproducible from the repository plus environment secrets through a documented pipeline or release script with no manual console edits. Rolling back SHALL be possible by redeploying the previous image version while preserving data.

#### Scenario: Deployment runs from repository state
- **WHEN** the documented deploy procedure runs against the hosting environment from a clean repository checkout with secrets configured
- **THEN** the new API image is live after migrations and the health endpoint answers 200

#### Scenario: Rollback restores the previous API version
- **WHEN** the previous API image version is redeployed after a release
- **THEN** the API serves the previous version's behaviour and existing data remains intact

### Requirement: Release mobile build targets the hosted API and passes device smoke checks

A release (non-development-menu) mobile build SHALL be configured with the hosted API base URL and the public Mapbox token, installable on Android and iOS, and verified on real devices or simulators against the hosted API before sign-off.

#### Scenario: Android release build passes the smoke checklist on a physical device
- **WHEN** the Android release build is installed on a physical device and the smoke checklist is executed against the hosted API
- **THEN** the device shows map rendering with Event pins, location allowed (25 km radius) and denied (Naples fallback, region-wide results), text/date/radius/province/category/free filters, Event detail, Ticket Link CTA opening the external URL with the anonymous click aggregate increased on the hosted API, signup with email verification, sign-in, save/follow and account export/delete as shipped, including a real GPS fix

#### Scenario: iOS release build passes the core smoke checklist
- **WHEN** the iOS release build is installed and the core discovery, sign-in and ticket-link flows are executed against the hosted API
- **THEN** each flow is observed as working or the blocking cause is recorded (for example missing Apple credentials)
