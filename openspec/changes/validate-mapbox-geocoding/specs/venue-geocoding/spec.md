# Spec Delta

## Purpose

Defines how a Venue address is converted into map coordinates through Mapbox inside Campania, how explicit manual coordinates take precedence, and how geocoding misses or failures leave the Venue without coordinates.

## ADDED Requirements

### Requirement: Venue addresses geocode to coordinates within Campania

When a Venue is written without manual coordinates and has an address (or at least a name and city), the API SHALL resolve coordinates by forward geocoding through Mapbox, restricted to Italy and the Campania bounding box and requesting Italian results, and SHALL store the resulting latitude and longitude on the Venue.

#### Scenario: Street address geocodes on Venue creation
- **WHEN** an admin creates a Venue with address "Via Toledo 1", city "Napoli" and no coordinates
- **THEN** a forward-geocoding request is made with the address, city, country `it`, Italian language and the Campania bounding box, and the stored Venue carries the returned latitude and longitude

#### Scenario: Venue without address geocodes by name and city
- **WHEN** an admin creates a Venue with only a name and city and no coordinates
- **THEN** the geocoding query is built from the name and city and returned coordinates are stored on the Venue

### Requirement: Manual coordinates take precedence over geocoding

Explicit latitude and longitude supplied for a Venue SHALL be stored as-is and MUST NOT trigger a geocoding request. Updating a Venue's address or city SHALL trigger geocoding only when the Venue has no stored coordinates yet; it MUST NOT move an existing pin.

#### Scenario: Manual pin skips geocoding
- **WHEN** an admin creates a Venue supplying explicit latitude and longitude
- **THEN** no geocoding request is made and the Venue stores exactly the supplied coordinates

#### Scenario: Address change re-geocodes only without a pin
- **WHEN** an admin changes the address of a Venue that has coordinates, and separately of a Venue that has none
- **THEN** the pinned Venue keeps its coordinates with no geocoding call, and the unpinned Venue receives geocoded coordinates

### Requirement: Returned coordinates must fall inside Campania

A geocoding hit SHALL be accepted only when its coordinates lie inside the Campania bounding box used for the request; a hit outside that box MUST be treated as a miss.

#### Scenario: Out-of-region hit is rejected
- **WHEN** the geocoding provider returns coordinates outside the Campania bounding box
- **THEN** the Venue is stored without coordinates as if the lookup missed

### Requirement: Geocoding misses and failures leave coordinates unset

When the provider returns no feature, an error status, a malformed payload, a network failure or a timeout, the Venue write SHALL still succeed with coordinates unset so an admin can supply a manual pin later.

#### Scenario: Empty provider result still saves the Venue
- **WHEN** Mapbox returns no matching feature for a Venue address
- **THEN** the write succeeds and the Venue has no coordinates

#### Scenario: Provider outage still saves the Venue
- **WHEN** the geocoding request fails with a network error, timeout or server error
- **THEN** the write succeeds and the Venue has no coordinates
