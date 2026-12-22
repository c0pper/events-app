import type { DatePreset, GeoPoint } from './presets';
import { dateRangeFor } from './presets';

export type SortMode = 'soonest' | 'nearest';

export interface Filters {
  text: string;
  datePreset: DatePreset;
  radiusKm: number | null;
  city: string;
  province: string | null;
  category: string | null;
  freeOnly: boolean;
}

export const DEFAULT_FILTERS: Filters = {
  text: '',
  datePreset: 'all',
  radiusKm: null,
  city: '',
  province: null,
  category: null,
  freeOnly: false,
};

/**
 * Builds the query for `GET /api/v1/events`.
 * Geo parameters are sent whenever a center is known; the API only applies
 * them for radius filtering and nearest sorting.
 */
export function buildEventsQuery(
  filters: Filters,
  center: GeoPoint | null,
  sort: SortMode,
  now: Date = new Date(),
): URLSearchParams {
  const params = new URLSearchParams();

  const { from, to } = dateRangeFor(filters.datePreset, now);
  if (from) params.set('from', from.toISOString());
  if (to) params.set('to', to.toISOString());

  const text = filters.text.trim();
  if (text) params.set('q', text);
  const city = filters.city.trim();
  if (city) params.set('city', city);
  if (filters.province) params.set('province', filters.province);
  if (filters.category) params.set('category', filters.category);
  if (filters.freeOnly) params.set('free_only', 'true');

  if (center) {
    params.set('latitude', String(center.latitude));
    params.set('longitude', String(center.longitude));
    if (filters.radiusKm != null) {
      params.set('radius_km', String(filters.radiusKm));
    }
    if (sort === 'nearest') {
      params.set('sort', 'nearest');
    }
  }

  params.set('limit', '200');
  return params;
}
