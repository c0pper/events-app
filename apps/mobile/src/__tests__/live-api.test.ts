/**
 * Live end-to-end wiring check: runs the app's real API client against a
 * running backend (executed by the "live-api" jest project in a plain node
 * environment — jest-expo stubs global fetch). Start the stack first or the
 * tests no-op with a warning:
 *
 *   docker compose -f infra/docker-compose.yml up -d db
 *   cd services/api && uv run events-seed
 *   uv run uvicorn events_api.app:app --port 8000
 *
 * Point the client at the server with EXPO_PUBLIC_API_URL before `npm test`
 * (the default is http://localhost:8000).
 */

import { beforeAll, describe, expect, it, jest } from '@jest/globals';

import { fetchEvent, fetchEvents, recordTicketClick } from '../api/client';
import {
  ApiError,
  followVenue,
  listFollowedVenues,
  listSavedEvents,
  saveEvent,
  signin,
  unsaveEvent,
  unfollowVenue,
} from '../api/auth';
import type { AuthSession } from '../api/auth';
import type { VenueDTO } from '../api/types';
import { buildEventsQuery, DEFAULT_FILTERS } from '../lib/filters';
import type { GeoPoint } from '../lib/presets';
import { NAPLES_CENTER } from '../lib/presets';

const BASE = process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000';
const DEMO_EMAIL = 'demo@example.com';
const DEMO_PASSWORD = 'demo-password-123';

let live = false;

beforeAll(async () => {
  jest.setTimeout(20_000);
  live = await ourApiReachable();
  if (!live) {
    console.warn(
      `Events API non raggiungibile su ${BASE}: i test live vengono saltati ` +
        '(avvia uvicorn + events-seed, vedi il commento in testa al file).',
    );
  }
});

async function ourApiReachable(): Promise<boolean> {
  try {
    const response = await fetch(`${BASE}/health`, {
      signal: AbortSignal.timeout(1500),
    });
    if (!response.ok) {
      return false;
    }
    // A foreign server on the port (e.g. another local dev project) would
    // answer /health too: confirm it is really our API.
    const body = (await response.json()) as { app?: string };
    return body.app === 'Events API';
  } catch {
    return false;
  }
}

function distanceKm(from: GeoPoint, to: GeoPoint): number {
  const toRad = (value: number): number => (value * Math.PI) / 180;
  const earthRadiusKm = 6371;
  const dLat = toRad(to.latitude - from.latitude);
  const dLon = toRad(to.longitude - from.longitude);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(from.latitude)) *
      Math.cos(toRad(to.latitude)) *
      Math.sin(dLon / 2) ** 2;
  return earthRadiusKm * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

function venuePoint(venue: VenueDTO | null): GeoPoint | null {
  if (venue == null || venue.latitude == null || venue.longitude == null) {
    return null;
  }
  return { latitude: venue.latitude, longitude: venue.longitude };
}

describe('live API wiring', () => {
  it('lists seeded events, sorted and map-ready', async () => {
    if (!live) return;

    const events = await fetchEvents(
      buildEventsQuery(DEFAULT_FILTERS, NAPLES_CENTER, 'soonest'),
    );
    expect(events.length).toBe(8);
    const starts = events.map((event) => event.starts_at);
    expect(starts).toEqual([...starts].sort());

    const jazz = events.find((event) => event.title === 'Neapolis Jazz Night');
    expect(jazz).toBeDefined();
    expect(venuePoint(jazz?.venue ?? null)).not.toBeNull();
  });

  it('filters by text, radius and nearest sort', async () => {
    if (!live) return;

    const jazzOnly = await fetchEvents(
      buildEventsQuery({ ...DEFAULT_FILTERS, text: 'jazz' }, null, 'soonest'),
    );
    expect(new Set(jazzOnly.map((event) => event.title))).toEqual(
      new Set(['Neapolis Jazz Night', 'Salerno Summer Blues']),
    );

    // a 5 km radius around Naples drops the Salerno venue (~45 km away)
    const nearNaples = await fetchEvents(
      buildEventsQuery(
        { ...DEFAULT_FILTERS, radiusKm: 5 },
        NAPLES_CENTER,
        'soonest',
      ),
    );
    expect(nearNaples.length).toBeGreaterThan(0);
    expect(nearNaples.length).toBeLessThan(8);
    for (const event of nearNaples) {
      const point = venuePoint(event.venue);
      expect(point).not.toBeNull();
      expect(distanceKm(NAPLES_CENTER, point!)).toBeLessThan(6);
    }

    // nearest sort puts the closest venue's event first
    const nearest = await fetchEvents(
      buildEventsQuery(DEFAULT_FILTERS, NAPLES_CENTER, 'nearest'),
    );
    expect(nearest.length).toBe(8);
    const first = venuePoint(nearest[0].venue);
    const last = venuePoint(nearest[nearest.length - 1].venue);
    expect(first).not.toBeNull();
    expect(last).not.toBeNull();
    expect(distanceKm(NAPLES_CENTER, first!)).toBeLessThan(
      distanceKm(NAPLES_CENTER, last!),
    );
  });

  it('serves event detail with ticket links and counts clicks', async () => {
    if (!live) return;

    const events = await fetchEvents(
      buildEventsQuery(
        { ...DEFAULT_FILTERS, text: 'Neapolis Jazz' },
        null,
        'soonest',
      ),
    );
    const listed = events[0];
    const detail = await fetchEvent(listed.id);
    expect(detail.ticket_links.length).toBe(2);
    const primary = detail.ticket_links.find((link) => link.is_primary);
    expect(primary?.source).toBe('ticketone');

    const before = await recordTicketClick(primary!.id);
    const after = await recordTicketClick(primary!.id);
    expect(after).toBe(before + 1);
  });

  it('signs in the demo user and saves/follows', async () => {
    if (!live) return;

    await expect(signin(DEMO_EMAIL, 'password-sbagliata')).rejects.toThrow(
      ApiError,
    );

    const session: AuthSession = await signin(DEMO_EMAIL, DEMO_PASSWORD);
    expect(session.access_token).toBeTruthy();

    const events = await fetchEvents(
      buildEventsQuery(DEFAULT_FILTERS, NAPLES_CENTER, 'soonest'),
    );
    const target = events[0];

    await saveEvent(session, target.id);
    const saved = await listSavedEvents(session);
    expect(saved.map((event) => event.id)).toContain(target.id);

    await unsaveEvent(session, target.id);
    const savedAfter = await listSavedEvents(session);
    expect(savedAfter.map((event) => event.id)).not.toContain(target.id);

    const venueId = target.venue!.id;
    await followVenue(session, venueId);
    const followed = await listFollowedVenues(session);
    expect(followed.map((venue) => venue.id)).toContain(venueId);

    await unfollowVenue(session, venueId);
    const followedAfter = await listFollowedVenues(session);
    expect(followedAfter.map((venue) => venue.id)).not.toContain(venueId);
  });
});
