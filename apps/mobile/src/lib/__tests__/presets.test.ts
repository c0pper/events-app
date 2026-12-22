import { describe, expect, it } from '@jest/globals';

import { dateRangeFor } from '../presets';

function iso(date: Date | undefined): string | undefined {
  return date?.toISOString();
}

describe('dateRangeFor (Europe/Rome)', () => {
  it('today spans local midnight to the next midnight (winter, UTC+1)', () => {
    // 2026-12-22 10:30 UTC = 11:30 in Rome (CET, UTC+1)
    const now = new Date('2026-12-22T10:30:00Z');
    const { from, to } = dateRangeFor('today', now);
    expect(iso(from)).toBe('2026-12-21T23:00:00.000Z');
    expect(iso(to)).toBe('2026-12-22T23:00:00.000Z');
  });

  it('today spans local midnight to the next midnight (summer, UTC+2)', () => {
    const now = new Date('2026-07-15T10:30:00Z');
    const { from, to } = dateRangeFor('today', now);
    expect(iso(from)).toBe('2026-07-14T22:00:00.000Z');
    expect(iso(to)).toBe('2026-07-15T22:00:00.000Z');
  });

  it('tonight spans 18:00 to the next morning 06:00 Rome time', () => {
    const now = new Date('2026-12-22T10:30:00Z');
    const { from, to } = dateRangeFor('tonight', now);
    expect(iso(from)).toBe('2026-12-22T17:00:00.000Z');
    expect(iso(to)).toBe('2026-12-23T05:00:00.000Z');
  });

  it('weekend on a weekday resolves to the upcoming Friday to Monday', () => {
    // 2026-12-23 is a Wednesday
    const now = new Date('2026-12-23T14:00:00Z');
    const { from, to } = dateRangeFor('weekend', now);
    expect(iso(from)).toBe('2026-12-24T23:00:00.000Z'); // Friday 25th 00:00 Rome
    expect(iso(to)).toBe('2026-12-27T23:00:00.000Z'); // Monday 28th 00:00 Rome
  });

  it('weekend on Saturday resolves to the current weekend', () => {
    // 2026-12-26 is a Saturday
    const now = new Date('2026-12-26T09:00:00Z');
    const { from } = dateRangeFor('weekend', now);
    expect(iso(from)).toBe('2026-12-24T23:00:00.000Z'); // the ongoing Friday
  });

  it('d7 and d30 span seven and thirty local days', () => {
    const now = new Date('2026-12-22T10:30:00Z');

    const week = dateRangeFor('d7', now);
    expect(week.to && week.from && week.to.getTime() - week.from.getTime()).toBe(
      7 * 86_400_000,
    );

    const month = dateRangeFor('d30', now);
    expect(month.to && month.from && month.to.getTime() - month.from.getTime()).toBe(
      30 * 86_400_000,
    );
  });

  it('all applies no date filter', () => {
    const { from, to } = dateRangeFor('all', new Date());
    expect(from).toBeUndefined();
    expect(to).toBeUndefined();
  });
});
