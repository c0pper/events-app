import { describe, expect, it } from '@jest/globals';

import { buildEventsQuery, DEFAULT_FILTERS } from '../filters';
import { NAPLES_CENTER } from '../presets';

const NOW = new Date('2026-12-22T10:30:00Z');

describe('buildEventsQuery', () => {
  it('sends only the limit for default filters without a center', () => {
    const params = buildEventsQuery(DEFAULT_FILTERS, null, 'soonest', NOW);
    expect(params.get('limit')).toBe('200');
    expect(Array.from(params.keys()).sort()).toEqual(['limit']);
  });

  it('maps text and city to trimmed q/city params', () => {
    const params = buildEventsQuery(
      { ...DEFAULT_FILTERS, text: '  indie ', city: ' salerno ' },
      null,
      'soonest',
      NOW,
    );
    expect(params.get('q')).toBe('indie');
    expect(params.get('city')).toBe('salerno');
  });

  it('maps province, category and freeOnly', () => {
    const params = buildEventsQuery(
      {
        ...DEFAULT_FILTERS,
        province: 'SA',
        category: 'concert',
        freeOnly: true,
      },
      null,
      'soonest',
      NOW,
    );
    expect(params.get('province')).toBe('SA');
    expect(params.get('category')).toBe('concert');
    expect(params.get('free_only')).toBe('true');
  });

  it('omits free_only when off and optional fields when unset', () => {
    const params = buildEventsQuery(DEFAULT_FILTERS, null, 'soonest', NOW);
    expect(params.get('free_only')).toBeNull();
    expect(params.get('q')).toBeNull();
    expect(params.get('province')).toBeNull();
  });

  it('sends date range endpoints in ISO format', () => {
    const params = buildEventsQuery(
      { ...DEFAULT_FILTERS, datePreset: 'today' },
      null,
      'soonest',
      NOW,
    );
    expect(params.get('from')).toBe('2026-12-21T23:00:00.000Z');
    expect(params.get('to')).toBe('2026-12-22T23:00:00.000Z');
  });

  it('sends the center with radius but keeps soonest as the default sort', () => {
    const params = buildEventsQuery(
      { ...DEFAULT_FILTERS, radiusKm: 25 },
      NAPLES_CENTER,
      'soonest',
      NOW,
    );
    expect(params.get('latitude')).toBe(String(NAPLES_CENTER.latitude));
    expect(params.get('longitude')).toBe(String(NAPLES_CENTER.longitude));
    expect(params.get('radius_km')).toBe('25');
    expect(params.get('sort')).toBeNull();
  });

  it('requests nearest sort only together with a center', () => {
    const withCenter = buildEventsQuery(
      DEFAULT_FILTERS,
      NAPLES_CENTER,
      'nearest',
      NOW,
    );
    expect(withCenter.get('sort')).toBe('nearest');

    // without a center the client must not ask the API to sort by distance
    const withoutCenter = buildEventsQuery(
      { ...DEFAULT_FILTERS, radiusKm: 25 },
      null,
      'nearest',
      NOW,
    );
    expect(withoutCenter.get('sort')).toBeNull();
    expect(withoutCenter.get('radius_km')).toBeNull();
    expect(withoutCenter.get('latitude')).toBeNull();
  });
});
