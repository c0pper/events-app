import {
  Camera,
  CircleLayer,
  MapView,
  ShapeSource,
  UserLocation,
} from '@rnmapbox/maps';
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';

import type { EventDTO } from '../api/types';
import {
  ApiError,
  followVenue,
  listFollowedVenues,
  listSavedEvents,
  saveEvent,
  unfollowVenue,
  unsaveEvent,
} from '../api/auth';
import type { AuthSession } from '../api/auth';
import {
  DEFAULT_FILTERS,
  type Filters,
  type SortMode,
} from '../lib/filters';
import {
  CATEGORIES,
  DATE_PRESETS,
  DEFAULT_RADIUS_KM,
  NAPLES_CENTER,
  PROVINCE_OPTIONS,
  RADIUS_OPTIONS,
  type GeoPoint,
} from '../lib/presets';
import { useSession } from '../session/SessionContext';
import { EventDetail } from './EventDetail';
import { EventsSheet, PEEK_HEIGHT } from './EventsSheet';
import { ChipRow } from './FilterChips';
import { ProfileModal } from './ProfileModal';
import { useDiscovery } from './useDiscovery';
import { useLocation } from './useLocation';

interface MapRegionFeature {
  geometry: { coordinates: number[] };
}

interface PinPressEvent {
  features: { properties: { [name: string]: unknown } | null }[];
}

type RadiusChoice = { kind: 'auto' } | { kind: 'fixed'; value: number | null };

function roughlyEqual(a: GeoPoint, b: GeoPoint, epsilonDeg = 0.02): boolean {
  return (
    Math.abs(a.latitude - b.latitude) < epsilonDeg &&
    Math.abs(a.longitude - b.longitude) < epsilonDeg
  );
}

export function EventMapScreen() {
  const { status: locationStatus, location } = useLocation();
  const { session, setSession } = useSession();

  const [filters, setFilters] = useState<Filters>(DEFAULT_FILTERS);
  const [sort, setSort] = useState<SortMode>('soonest');
  const [centerOverride, setCenterOverride] = useState<GeoPoint | null>(null);
  const [radiusChoice, setRadiusChoice] = useState<RadiusChoice>({ kind: 'auto' });
  const [showFilters, setShowFilters] = useState(false);
  const [areaDirty, setAreaDirty] = useState(false);
  const [sheetHeight, setSheetHeight] = useState(PEEK_HEIGHT);
  const [selected, setSelected] = useState<EventDTO | null>(null);
  const [profileOpen, setProfileOpen] = useState(false);
  const [savedIds, setSavedIds] = useState<readonly string[]>([]);
  const [followedIds, setFollowedIds] = useState<readonly string[]>([]);

  const cameraRef = useRef<Camera>(null);
  const mapCenterRef = useRef<GeoPoint | null>(null);

  // Derived defaults (no state sync in effects): the active center is the
  // user's searched area, else the device location, else Naples when location
  // is denied; the radius defaults to 25km around the device, region-wide
  // otherwise.
  const radiusKm =
    radiusChoice.kind === 'auto'
      ? location != null
        ? DEFAULT_RADIUS_KM
        : null
      : radiusChoice.value;
  const activeCenter =
    centerOverride ??
    location ??
    (locationStatus === 'denied' || locationStatus === 'unavailable'
      ? NAPLES_CENTER
      : null);

  const effectiveFilters: Filters = { ...filters, radiusKm };

  // Fly to the device position when it arrives after the map has mounted.
  useEffect(() => {
    if (location && cameraRef.current) {
      cameraRef.current.flyTo([location.longitude, location.latitude], 600);
    }
  }, [location]);

  // Saved/followed markers: fetched per session (empty while signed out).
  const savedSet = useMemo(
    () => new Set(session ? savedIds : []),
    [session, savedIds],
  );
  const followedSet = useMemo(
    () => new Set(session ? followedIds : []),
    [session, followedIds],
  );

  const reloadSaved = useCallback((activeSession: AuthSession) => {
    listSavedEvents(activeSession)
      .then((events) => setSavedIds(events.map((event) => event.id)))
      .catch(() => undefined);
  }, []);

  const reloadFollowed = useCallback((activeSession: AuthSession) => {
    listFollowedVenues(activeSession)
      .then((venues) => setFollowedIds(venues.map((venue) => venue.id)))
      .catch(() => undefined);
  }, []);

  useEffect(() => {
    if (!session) {
      return;
    }
    reloadSaved(session);
    reloadFollowed(session);
  }, [session, reloadSaved, reloadFollowed]);

  const toggleSave = async (event: EventDTO) => {
    if (!session) {
      setProfileOpen(true);
      return;
    }
    const wasSaved = savedSet.has(event.id);
    try {
      if (wasSaved) {
        await unsaveEvent(session, event.id);
      } else {
        await saveEvent(session, event.id);
      }
      setSavedIds((ids) =>
        wasSaved ? ids.filter((id) => id !== event.id) : [...ids, event.id],
      );
    } catch (cause) {
      if (cause instanceof ApiError && cause.status === 401) {
        setSession(null);
        setProfileOpen(true);
      }
    }
  };

  const toggleFollow = async (event: EventDTO) => {
    const venueId = event.venue?.id;
    if (!session || !venueId) {
      if (!session) {
        setProfileOpen(true);
      }
      return;
    }
    const wasFollowing = followedSet.has(venueId);
    try {
      if (wasFollowing) {
        await unfollowVenue(session, venueId);
      } else {
        await followVenue(session, venueId);
      }
      setFollowedIds((ids) =>
        wasFollowing ? ids.filter((id) => id !== venueId) : [...ids, venueId],
      );
    } catch (cause) {
      if (cause instanceof ApiError && cause.status === 401) {
        setSession(null);
        setProfileOpen(true);
      }
    }
  };

  const { events, loading, error, refresh } = useDiscovery(
    activeCenter,
    effectiveFilters,
    sort,
  );

  const pins = useMemo(
    (): GeoJSON.FeatureCollection => ({
      type: 'FeatureCollection',
      features: events.flatMap((event) => {
        const { latitude, longitude } = event.venue ?? {};
        if (latitude == null || longitude == null) {
          return [];
        }
        return [
          {
            type: 'Feature' as const,
            id: event.id,
            geometry: { type: 'Point' as const, coordinates: [longitude, latitude] },
            properties: { id: event.id },
          },
        ];
      }),
    }),
    [events],
  );

  const handleRegionChange = useCallback(
    (feature: MapRegionFeature) => {
      const [longitude = 0, latitude = 0] = feature.geometry.coordinates;
      const center: GeoPoint = { latitude, longitude };
      mapCenterRef.current = center;
      const geoRelevant = radiusKm != null || sort === 'nearest';
      setAreaDirty(
        geoRelevant && activeCenter != null && !roughlyEqual(center, activeCenter),
      );
    },
    [radiusKm, sort, activeCenter],
  );

  const handlePinPress = useCallback(
    (event: PinPressEvent) => {
      const id = event.features[0]?.properties?.['id'];
      if (typeof id !== 'string') {
        return;
      }
      const found = events.find((item) => item.id === id);
      if (found) {
        setSelected(found);
      }
    },
    [events],
  );

  const searchThisArea = () => {
    const center = mapCenterRef.current;
    if (!center) {
      return;
    }
    setCenterOverride(center);
    setAreaDirty(false);
  };

  const setRadius = (value: number | null) => {
    setRadiusChoice({ kind: 'fixed', value });
    if (value != null && activeCenter && cameraRef.current) {
      cameraRef.current.flyTo(
        [activeCenter.longitude, activeCenter.latitude],
        400,
      );
    }
  };

  const initialCenter = location ?? NAPLES_CENTER;

  return (
    <View style={styles.container}>
      <MapView
        style={styles.map}
        styleURL="mapbox://styles/mapbox/standard"
        scaleBarEnabled={false}
        logoPosition={Platform.OS === 'android' ? { bottom: 220, left: 8 } : undefined}
        attributionPosition={
          Platform.OS === 'android' ? { bottom: 220, right: 8 } : undefined
        }
        onRegionDidChange={handleRegionChange}
      >
        <Camera
          ref={cameraRef}
          defaultSettings={{
            centerCoordinate: [initialCenter.longitude, initialCenter.latitude],
            zoomLevel: 11,
            pitch: 0,
            heading: 0,
          }}
        />
        {location != null && <UserLocation visible />}
        <ShapeSource id="event-pins" shape={pins} onPress={handlePinPress}>
          <CircleLayer
            id="event-circles"
            style={{
              circleColor: '#E11D48',
              circleRadius: ['interpolate', ['exponential', 2], ['zoom'], 8, 4, 14, 9],
              circleStrokeColor: '#FFFFFF',
              circleStrokeWidth: 2,
            }}
          />
        </ShapeSource>
      </MapView>

      <View style={styles.topBar}>
        <TextInput
          style={styles.searchInput}
          placeholder="Cerca eventi, locali, città…"
          placeholderTextColor="#8FA3C4"
          value={filters.text}
          onChangeText={(text) => setFilters((current) => ({ ...current, text }))}
          returnKeyType="search"
        />
        <Pressable
          style={styles.accountButton}
          onPress={() => setProfileOpen(true)}
          accessibilityLabel="Area personale"
        >
          <Text style={styles.accountIcon}>{session ? '👤' : '🔐'}</Text>
        </Pressable>
        <Pressable
          style={styles.filterButton}
          onPress={() => setShowFilters((value) => !value)}
        >
          <Text style={styles.filterButtonText}>
            {showFilters ? 'Chiudi' : 'Filtri'}
          </Text>
        </Pressable>
      </View>

      {showFilters && (
        <ScrollView style={styles.filtersPanel} bounces={false}>
          <ChipRow
            label="Date"
            options={DATE_PRESETS}
            value={filters.datePreset}
            onChange={(datePreset) =>
              setFilters((current) => ({ ...current, datePreset }))
            }
          />
          <ChipRow
            label="Raggio"
            options={RADIUS_OPTIONS}
            value={radiusKm}
            onChange={setRadius}
          />
          <ChipRow
            label="Categoria"
            options={CATEGORIES}
            value={filters.category}
            onChange={(category) => setFilters((current) => ({ ...current, category }))}
          />
          <ChipRow
            label="Provincia"
            options={PROVINCE_OPTIONS}
            value={filters.province}
            onChange={(province) => setFilters((current) => ({ ...current, province }))}
          />
          <View style={styles.cityRow}>
            <TextInput
              style={styles.cityInput}
              placeholder="Città…"
              placeholderTextColor="#8FA3C4"
              value={filters.city}
              onChangeText={(city) => setFilters((current) => ({ ...current, city }))}
              autoCapitalize="none"
            />
            <Pressable
              style={[styles.freeChip, filters.freeOnly && styles.freeChipActive]}
              onPress={() =>
                setFilters((current) => ({ ...current, freeOnly: !current.freeOnly }))
              }
            >
              <Text
                style={[styles.freeChipText, filters.freeOnly && styles.freeChipTextActive]}
              >
                Solo gratis
              </Text>
            </Pressable>
          </View>
        </ScrollView>
      )}

      {areaDirty && (
        <Pressable
          style={[styles.searchAreaButton, { bottom: sheetHeight + 12 }]}
          onPress={searchThisArea}
        >
          <Text style={styles.searchAreaText}>Cerca in quest&apos;area</Text>
        </Pressable>
      )}

      <EventsSheet
        events={events}
        loading={loading}
        error={error}
        sort={sort}
        onToggleSort={() =>
          setSort((value) => (value === 'soonest' ? 'nearest' : 'soonest'))
        }
        onSelectEvent={setSelected}
        onRefresh={refresh}
        onSnapChange={setSheetHeight}
      />

      <EventDetail
        event={selected}
        onClose={() => setSelected(null)}
        saved={selected != null && savedSet.has(selected.id)}
        following={selected?.venue != null && followedSet.has(selected.venue.id)}
        onToggleSave={toggleSave}
        onToggleFollow={toggleFollow}
      />

      <ProfileModal
        visible={profileOpen}
        onClose={() => setProfileOpen(false)}
        onSavedChanged={() => session && reloadSaved(session)}
        onFollowedChanged={() => session && reloadFollowed(session)}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  map: {
    flex: 1,
  },
  topBar: {
    flexDirection: 'row',
    gap: 8,
    left: 12,
    position: 'absolute',
    right: 12,
    top: 64,
  },
  searchInput: {
    backgroundColor: 'rgba(11, 31, 58, 0.92)',
    borderRadius: 12,
    color: '#FFFFFF',
    flex: 1,
    fontSize: 15,
    paddingHorizontal: 14,
    paddingVertical: 10,
  },
  filterButton: {
    backgroundColor: '#E11D48',
    borderRadius: 12,
    justifyContent: 'center',
    paddingHorizontal: 16,
  },
  filterButtonText: {
    color: '#FFFFFF',
    fontWeight: '600',
  },
  accountButton: {
    backgroundColor: 'rgba(11, 31, 58, 0.92)',
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 12,
  },
  accountIcon: {
    fontSize: 16,
  },
  filtersPanel: {
    backgroundColor: 'rgba(11, 31, 58, 0.96)',
    borderRadius: 14,
    left: 12,
    maxHeight: 340,
    padding: 12,
    position: 'absolute',
    right: 12,
    top: 124,
  },
  cityRow: {
    alignItems: 'center',
    flexDirection: 'row',
    gap: 8,
  },
  cityInput: {
    backgroundColor: 'rgba(255, 255, 255, 0.10)',
    borderRadius: 12,
    color: '#FFFFFF',
    flex: 1,
    fontSize: 14,
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  freeChip: {
    backgroundColor: 'rgba(255, 255, 255, 0.10)',
    borderRadius: 16,
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  freeChipActive: {
    backgroundColor: '#E11D48',
  },
  freeChipText: {
    color: '#DCE6F5',
    fontSize: 13,
  },
  freeChipTextActive: {
    color: '#FFFFFF',
    fontWeight: '600',
  },
  searchAreaButton: {
    alignSelf: 'center',
    backgroundColor: '#E11D48',
    borderRadius: 20,
    paddingHorizontal: 16,
    paddingVertical: 10,
    position: 'absolute',
  },
  searchAreaText: {
    color: '#FFFFFF',
    fontWeight: '600',
  },
});
