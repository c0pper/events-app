import * as Location from 'expo-location';
import { useEffect, useState } from 'react';

import type { GeoPoint } from '../lib/presets';

export type LocationStatus = 'pending' | 'granted' | 'denied';

interface LocationState {
  status: LocationStatus;
  /** Device coordinates, or null when unavailable: the screen falls back to Naples. */
  location: GeoPoint | null;
}

/**
 * Requests foreground location once on mount.
 * Denied or failed requests leave `location` null so the caller can fall back
 * to the Naples center and the city/province picker.
 */
export function useLocation(): LocationState {
  const [status, setStatus] = useState<LocationStatus>('pending');
  const [location, setLocation] = useState<GeoPoint | null>(null);

  useEffect(() => {
    let active = true;

    (async () => {
      try {
        const { status: permission } =
          await Location.requestForegroundPermissionsAsync();
        if (!active) return;
        if (permission !== 'granted') {
          setStatus('denied');
          return;
        }
        const position = await Location.getCurrentPositionAsync({
          accuracy: Location.Accuracy.Balanced,
        });
        if (!active) return;
        setLocation({
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
        });
        setStatus('granted');
      } catch {
        if (active) {
          setStatus('denied');
        }
      }
    })();

    return () => {
      active = false;
    };
  }, []);

  return { status, location };
}
