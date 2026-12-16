# External sources and ingestion policy

For the Campania MVP we start with a small set of sources (TicketOne, Eventbrite, and admin/manual venue submissions) using periodic sync (every 6 hours) plus manual "run now" in admin. Official APIs/feeds are preferred; respectful scraping is allowed only when no official method is available. Each run stores raw payloads and external source IDs for idempotent upserts, then normalizes records into Source Listings.

A scraped/imported listing auto-publishes only when minimum fields are present (title, start datetime in Europe/Rome, venue name + geocodable address or linked Venue, at least one Ticket/Source URL, category/type) and dedupe confidence is high; otherwise it goes to the admin review queue. DICE, Xceed, venue social pages, and local sites are additive later adapters. This limits legal/operational risk and keeps data quality manageable while supporting the full pipeline.
