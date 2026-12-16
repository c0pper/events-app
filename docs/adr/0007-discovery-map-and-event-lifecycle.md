# Discovery map and event lifecycle

The mobile app is map-dominant (map + list bottom sheet). Default discovery uses device location when permitted with a 25 km radius; when location is denied it falls back to a Campania city picker (default Naples area). Results can be refreshed by map pan/zoom ("search this area") and filtered by text, date (today/weekend/date/range), distance, genre/type, free/paid, and "tonight". Default sort is soonest start; "nearest" uses device location or map center.

Events use explicit lifecycle states. Cancelled or postponed Events remain visible on detail and in saved/followed contexts with a status badge, but are hidden from default upcoming map/search results unless explicitly requested. Sold out Events remain visible with badge and Ticket Links. Postponed Events may be marked "new date TBA". Past Events leave default upcoming views after end (or a short grace window) but remain accessible by direct link.
