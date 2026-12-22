import { describe, expect, it } from '@jest/globals';

import type { EventDTO } from '../../api/types';
import {
  formatEventDateLong,
  formatEventDateShort,
  formatPrice,
  statusColor,
  statusLabel,
  venueAddress,
  venueLine,
} from '../format';

function event(partial: Partial<EventDTO>): EventDTO {
  return {
    id: 'id',
    venue_id: 'venue',
    venue: null,
    title: 'Titolo',
    description: null,
    category: 'concert',
    starts_at: '2026-12-26T20:00:00Z',
    ends_at: null,
    lineup_text: null,
    price_type: 'paid',
    price_min: null,
    price_max: null,
    price_note: null,
    image_url: null,
    status: 'scheduled',
    ticket_links: [],
    ...partial,
  };
}

describe('formatting', () => {
  it('renders dates in Europe/Rome local time', () => {
    // 20:00 UTC is 21:00 in Rome (CET)
    expect(formatEventDateShort('2026-12-26T20:00:00Z')).toBe('sab 26 dic · 21:00');
    expect(formatEventDateLong('2026-12-26T20:00:00Z')).toBe(
      'sabato 26 dicembre · 21:00',
    );
  });

  it('renders summer dates with the UTC+2 offset', () => {
    expect(formatEventDateShort('2026-07-15T18:30:00Z')).toBe('mer 15 lug · 20:30');
  });

  it('renders free and paid prices', () => {
    expect(formatPrice(event({ price_type: 'free' }))).toBe('Ingresso libero');
    expect(formatPrice(event({ price_min: '15.00' }))).toBe('da €15');
    expect(formatPrice(event({ price_min: 15, price_max: 25 }))).toBe('€15–€25');
    expect(formatPrice(event({ price_min: '12.50' }))).toBe('da €12.50');
    expect(formatPrice(event({ price_note: 'In cassa' }))).toBe('In cassa');
    expect(formatPrice(event({}))).toBe('Biglietti');
  });

  it('maps statuses to Italian labels and colors', () => {
    expect(statusLabel('sold_out')).toBe('Esaurito');
    expect(statusLabel('weird')).toBe('weird');
    expect(statusColor('scheduled')).toBe('#22C55E');
  });

  it('renders venue and address lines with graceful fallbacks', () => {
    const withVenue = event({
      venue: {
        id: 'v',
        name: 'Circolo Arci Neon',
        address: 'Via Toledo 1',
        city: 'Napoli',
        province: 'NA',
        region: 'Campania',
        country: 'IT',
        verification: 'verified',
        latitude: 40.8399,
        longitude: 14.2531,
      },
    });
    expect(venueLine(withVenue)).toBe('Circolo Arci Neon · Napoli');
    expect(venueAddress(withVenue)).toBe('Via Toledo 1, Napoli, NA');

    expect(venueLine(event({}))).toBe('Luogo da definire');
    expect(venueAddress(event({}))).toBeNull();
  });
});
