import * as Location from 'expo-location';
import { useEffect, useState } from 'react';

import type { GeoPoint } from '../lib/presets';

export type LocationStatus = 'pending' | 'granted' | 'denied' | 'unavailable';

interface LocationState {
  status: LocationStatus;
  /** Device coordinates, or null when unavailable: the caller falls back to Naples. */
  location: GeoPoint | null;
}

const CURRENT_POSITION_TIMEOUT_MS = 8000;
const LAST_KNOWN_MAX_AGE_MS = 5 * 60 * 1000;

function withTimeout<T>(promise: Promise<T>, ms: number): Promise<T | null> {
  return new Promise((resolve) => {
    const timer = setTimeout(() => resolve(null), ms);
    promise.then(
      (value) => {
        clearTimeout(timer);
        resolve(value);
      },
      () => {
        clearTimeout(timer);
        resolve(null);
      },
    );
  });
}

/**
 * Requests foreground location once on mount.
 *
 * A cached fix settles the UI immediately; a fresh fix replaces it when it
 * arrives within the timeout. When permission is denied, or no fix can be
 * obtained, `location` stays null so the caller falls back to Naples and the
 * city/province filters.
 */
export function useLocation(): LocationState {
  const [status, setStatus] = useState<LocationStatus>('pending');
  const [location, setLocation] = useState<GeoPoint | null>(null);

  useEffect(() => {
    let active = true;

    (async () => {
      let permission: Location.PermissionStatus;
      try {
        ({ status: permission } =
          await Location.requestForegroundPermissionsAsync());
      } catch {
        if (active) setStatus('denied');
        return;
      }
      if (!active) return;
      if (permission !== 'granted') {
        setStatus('denied');
        return;
      }

      const cached = await Location.getLastKnownPositionAsync({
        maxAge: LAST_KNOWN_MAX_AGE_MS,
      }).catch(() => null);
      if (!active) return;
      if (cached) {
        setLocation({
          latitude: cached.coords.latitude,
          longitude: cached.coords.longitude,
        });
        setStatus('granted');
      }

      const fresh = await withTimeout(
        Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Balanced }),
        CURRENT_POSITION_TIMEOUT_MS,
      );
      if (!active) return;
      if (fresh) {
        setLocation({
          latitude: fresh.coords.latitude,
          longitude: fresh.coords.longitude,
        });
        setStatus('granted');
      } else if (!cached) {
        setStatus('unavailable');
      }
    })();

    return () => {
      active = false;
    };
  }, []);

  return { status, location };
}
