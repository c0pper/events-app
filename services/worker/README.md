# Worker (Python)

Background jobs for ingestion and sync.

## Responsibilities
- Scheduled source sync (every 6h) + manual trigger
- Source adapters (TicketOne, Eventbrite, manual/admin)
- Raw payload + external ID storage (idempotent)
- Normalize to Source Listings, dedupe to Canonical Events, queue uncertain cases
