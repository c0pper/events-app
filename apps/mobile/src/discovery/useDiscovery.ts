import { useEffect, useState } from 'react';

import { fetchEvents } from '../api/client';
import type { EventDTO } from '../api/types';
import { buildEventsQuery } from '../lib/filters';
import type { Filters, SortMode } from '../lib/filters';
import type { GeoPoint } from '../lib/presets';

const DEBOUNCE_MS = 350;

interface DiscoveryState {
  events: EventDTO[];
  loading: boolean;
  error: string | null;
  refresh: () => void;
}

/** Fetches events whenever the center, filters or sort change (debounced). */
export function useDiscovery(
  center: GeoPoint | null,
  filters: Filters,
  sort: SortMode,
): DiscoveryState {
  const [events, setEvents] = useState<EventDTO[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [nonce, setNonce] = useState(0);

  const filterKey = JSON.stringify(filters);

  useEffect(() => {
    const controller = new AbortController();
    const timer = setTimeout(() => {
      setLoading(true);
      fetchEvents(buildEventsQuery(filters, center, sort), controller.signal)
        .then((rows) => {
          setEvents(rows);
          setError(null);
        })
        .catch((cause: unknown) => {
          if (controller.signal.aborted) return;
          setError(
            cause instanceof Error ? cause.message : 'Errore di rete inatteso',
          );
        })
        .finally(() => {
          if (!controller.signal.aborted) {
            setLoading(false);
          }
        });
    }, DEBOUNCE_MS);

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
    // filterKey serializes `filters`; center identity is stable per render.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [center, filterKey, sort, nonce]);

  return {
    events,
    loading,
    error,
    refresh: () => setNonce((value) => value + 1),
  };
}
