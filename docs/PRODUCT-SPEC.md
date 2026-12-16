# Product Spec (v1 baseline)

Baseline for a Campania, Italy music-events discovery product. This is the shared understanding captured during grilling; ADRs record the key decisions and `GLOSSARY.md` defines the domain language.

## 1) Product scope
- Full vision in v1: consumer discovery + venue-manager publishing + external ingestion.
- Mobile-first consumer experience; launch geography: **Campania, Italy**.
- Event scope: **music / live music** (concerts, DJ sets, live bands, acoustic bar gigs, festivals).
- Monetization now: none. Future room for affiliate/referral ticket links and venue promotion (not in v1).
- Delivery order (de-risked): **Milestone 1 consumer discovery on admin-seeded/manual data**, then add ingestion, then venue portal flows (all on the same schema/API).

## 2) Surfaces
- **React Native (Expo) mobile app** (TypeScript): consumer-facing, map-dominant.
- **Separate React web portal** (TypeScript): Venue Manager portal + admin backoffice.
- **Python backend API + worker**: serves app/portal, runs ingestion/sync jobs.

## 3) Users, auth, permissions
- **Consumer**: browses anonymously; must register to save events / follow venues. (From `idee`: "no login ma per salvare eventi bisogna registrarsi")
- **Venue Manager**: self-serve signup, creates a Venue or claims an existing Venue; both venue linkage and publishing rights require admin approval before going public. One manager can manage multiple venues; multiple managers per venue.
- **Admin**: bootstrapped/managed by us; approves venues/claims/events, resolves dedupe, manages sources, can suspend/unpublish.
- Auth methods: **Apple + Google + email/password**. Email verification + password reset. Same identity system across app/portal/API; roles: `consumer`, `venue_manager`, `admin` (multi-role allowed).
- GDPR-friendly basics: account deletion/export basics, session revocation; minimal tracking.

## 4) Core domain model (summary)
- Canonical **Venue** profiles (reusable). Scrapers/admin may create; managers claim; admin merges duplicates.
- **Source Listing**: source-specific record (venue submission, manual admin entry, TicketOne, Eventbrite, later DICE/Xceed/social/local).
- **Canonical Event**: single event shown to consumers, merged from Source Listings. Venue+start datetime+fuzzy title is default match key; uncertain matches go to admin review.
- Source precedence: approved Venue Manager data wins on conflicts; scraped/imported fills gaps. All ticket/source links are kept.
- Consumer actions: **Saved Event**, **Followed Venue** (no artist follow graph in v1).

## 5) Event data rules
- Required (publish minimum): title, category/type, start datetime (Europe/Rome), venue + geocodable address (or linked Venue), at least one ticket/source URL. 
- Optional: end datetime, description, image, price note, lineup/artist text, age limit.
- No recurrence engine in v1: recurring gigs are posted as separate events per date.
- Multi-day festival: single event with date range + optional per-day schedule note.
- Price: structured EUR fields: `free|paid` + optional min/max + optional note ("drink incluso", "TBD").
- Categories/taxonomy (Italian-first): Concerto, Live band, DJ set, Acustico/Bar, Festival, Jazz, Rock, Elettronica, Hip hop, Classica, Altro (+ optional text tags later).
- Images: one main image per event; uploads/imported images stored in MinIO (JPG/PNG/WebP, ~5MB max). Scraped image URL kept as reference; copy to MinIO when feasible.
- Lifecycle: `scheduled | cancelled | postponed | sold_out | ended`. Cancelled/postponed visible on detail/saved views with badge, hidden from default upcoming map/search unless requested. Postponed may be "new date TBA". Sold out remains visible with ticket links. Past events leave default upcoming views after end + 3h grace but remain accessible by direct link.

## 6) Discovery UX (mobile, map-dominant)
- Main view: Mapbox map + draggable list bottom sheet.
- Default: GPS location with radius **25 km** (permission prompt). If denied: Naples center + Campania city/province picker (Napoli, Salerno, Caserta, Avellino, Benevento/comuni).
- Search/filter: text search (event title, venue name, city/comune, genre/type, lineup/artist text), date (today/this weekend/pick date/range), distance radius, genre/type, free/paid, "tonight".
- Sort: default **soonest start**; toggle **nearest** (device location else map center).
- Map interaction: "search this area" on pan/zoom; area controls include radius + city/province picker.
- Event detail: shows status, venue, date/time, price, description/lineup, image, map/location, and ticket/source links.
- Ticket/source links: one primary CTA "Biglietti / Info" + secondary "Altre fonti" list. Priority: venue-manager link > admin-selected primary > official/manual source. All links visible.

## 7) Ingestion & ops
- Initial sources: **TicketOne + Eventbrite + manual/admin entry**. Additive later: DICE, Xceed, venue social pages, local sites.
- Mode: periodic sync every **6 hours** + manual "run now"; official APIs/feeds preferred, respectful scraping only when necessary.
- Pipeline: store raw payload + external source ID (idempotent) -> normalize to Source Listing -> auto-merge to Canonical Event when confident -> otherwise admin review queue.
- Auto-publish minimum: title, start datetime (Europe/Rome), venue name + geocodable address or linked Venue, >=1 ticket/source URL, category/type. Missing minimum => review queue.
- Admin backoffice queues/screens: venue approvals/claims, event approvals, dedupe review (merge/reject/link), source sync status/manual run/errors, venue/event unpublish/suspend.

## 8) Privacy & analytics
- Italian-only UI for v1 (Italian copy, EUR, 24h, local formats).
- Minimal tracking, no ad pixels, no third-party analytics SDK.
- Outbound ticket/source clicks recorded as **anonymous aggregate counts per event/source link** in our own DB (no user-level attribution).

## 9) Tech & hosting
- Mobile: React Native (Expo), TypeScript.
- Web portal: separate React app, TypeScript.
- Backend: Python API + job/queue worker.
- Data: Postgres + PostGIS.
- Object storage: MinIO (S3-compatible).
- Maps/geocoding: Mapbox (maps + geocoding/search) with manual pin-adjust fallback.
- Hosting: managed platform TBD, must support Python API+worker, Postgres/PostGIS, MinIO/S3-compatible storage, React portal hosting, Expo build/distribution.

## 10) Milestone 1 (first shippable)
- Consumer RN app shows Campania events on a Mapbox map + list bottom sheet.
- Seed/manual admin data powers the app (no public portal/scraping required to demo).
- Search/filter/sort by date and area; event detail + outbound ticket link.
- Anonymous browse + register/login to save events/follow venues.
- Schema/API designed to support later venue portal + ingestion without redesign.

## 11) Open/tunable defaults (not design forks)
- Sync frequency (default 6h), radius default (25km), past-event grace window (3h), image size limits (~5MB).
- DICE/Xceed/social adapter priority after v1 starter sources.
- Exact Italian taxonomy labels/copy polish.
- Managed hosting provider selection (must meet constraints in section 9).
