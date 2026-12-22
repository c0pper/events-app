/** Discovery defaults and Europe/Rome date presets. */

export const ROME = 'Europe/Rome';

export interface GeoPoint {
  latitude: number;
  longitude: number;
}

export const NAPLES_CENTER: GeoPoint = { latitude: 40.8518, longitude: 14.2681 };
export const DEFAULT_RADIUS_KM = 25;

export type DatePreset = 'all' | 'today' | 'tonight' | 'weekend' | 'd7' | 'd30';

export interface Option<T> {
  value: T;
  label: string;
}

export const DATE_PRESETS: readonly Option<DatePreset>[] = [
  { value: 'all', label: 'Tutte' },
  { value: 'today', label: 'Oggi' },
  { value: 'tonight', label: 'Stasera' },
  { value: 'weekend', label: 'Weekend' },
  { value: 'd7', label: '7 giorni' },
  { value: 'd30', label: '30 giorni' },
];

export const RADIUS_OPTIONS: readonly Option<number | null>[] = [
  { value: 5, label: '5 km' },
  { value: 10, label: '10 km' },
  { value: 25, label: '25 km' },
  { value: 50, label: '50 km' },
  { value: null, label: 'Tutta la regione' },
];

export const CATEGORIES: readonly Option<string | null>[] = [
  { value: null, label: 'Tutti' },
  { value: 'concert', label: 'Concerti' },
  { value: 'festival', label: 'Festival' },
  { value: 'dj', label: 'DJ' },
];

export const PROVINCES: readonly Option<string>[] = [
  { value: 'NA', label: 'Napoli' },
  { value: 'SA', label: 'Salerno' },
  { value: 'CE', label: 'Caserta' },
  { value: 'AV', label: 'Avellino' },
  { value: 'BN', label: 'Benevento' },
];

export const PROVINCE_OPTIONS: readonly Option<string | null>[] = [
  { value: null, label: 'Tutte' },
  ...PROVINCES,
];

// --- Europe/Rome wall-clock helpers -------------------------------------------

interface RomeWallClock {
  year: number;
  month: number; // 1-12
  day: number;
  hour: number;
  minute: number;
  second: number;
}

function romeWallClock(at: Date): RomeWallClock {
  const parts = new Intl.DateTimeFormat('en-US', {
    timeZone: ROME,
    hour12: false,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  }).formatToParts(at);
  const value = (type: string): number =>
    Number(parts.find((part) => part.type === type)?.value ?? 0);
  return {
    year: value('year'),
    month: value('month'),
    day: value('day'),
    hour: value('hour') % 24,
    minute: value('minute'),
    second: value('second'),
  };
}

/** Offset of Europe/Rome local time from UTC, in ms, at the given instant. */
function romeOffsetMs(at: Date): number {
  const wall = romeWallClock(at);
  const asUtc = Date.UTC(
    wall.year,
    wall.month - 1,
    wall.day,
    wall.hour,
    wall.minute,
    wall.second,
  );
  return asUtc - at.getTime();
}

/** UTC instant of a Europe/Rome wall-clock time (day/hour may overflow). */
function romeInstant(wall: RomeWallClock, hour: number, minute: number): Date {
  const guess = new Date(
    Date.UTC(wall.year, wall.month - 1, wall.day, hour, minute, 0),
  );
  return new Date(guess.getTime() - romeOffsetMs(guess));
}

function addDays(at: Date, days: number): Date {
  // Wall-clock day arithmetic; the result can be off by one hour only on the
  // two DST-switch nights per year, which is acceptable for range endpoints.
  return new Date(at.getTime() + days * 86_400_000);
}

function romeDayOfWeek(at: Date): number {
  const label = new Intl.DateTimeFormat('en-US', {
    timeZone: ROME,
    weekday: 'short',
  }).format(at);
  const index = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(label);
  return index >= 0 ? index : 0;
}

export interface DateRange {
  from?: Date;
  to?: Date;
}

/**
 * Range endpoints for a preset, in Europe/Rome local time.
 * `all` returns an empty range so the API applies no date filter.
 */
export function dateRangeFor(preset: DatePreset, now: Date): DateRange {
  const wall = romeWallClock(now);
  const midnight = romeInstant(wall, 0, 0);

  switch (preset) {
    case 'all':
      return {};
    case 'today':
      return { from: midnight, to: addDays(midnight, 1) };
    case 'tonight':
      return {
        from: romeInstant(wall, 18, 0),
        to: romeInstant({ ...wall, day: wall.day + 1 }, 6, 0),
      };
    case 'weekend': {
      // On Fri/Sat/Sun the current weekend; otherwise the upcoming one.
      const dow = romeDayOfWeek(now);
      const daysToFriday =
        dow === 0 ? -2 : dow === 6 ? -1 : (5 - dow + 7) % 7;
      const friday = addDays(midnight, daysToFriday);
      return { from: friday, to: addDays(friday, 3) };
    }
    case 'd7':
      return { from: midnight, to: addDays(midnight, 7) };
    case 'd30':
      return { from: midnight, to: addDays(midnight, 30) };
  }
}
