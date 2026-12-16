# Deduplication and source precedence

External and venue-submitted records are stored as Source Listings and merged into a single Canonical Event shown to Consumers. The default match key is same Venue + same start date/time + fuzzy title; uncertain matches go to an admin review queue. All Ticket Links are kept on the Canonical Event. For conflicting fields, approved Venue Manager data wins, with scraped/imported data used as fallback.
