/* eslint-disable react-hooks/refs -- The PanResponder config captures refs that
   are only read inside gesture callbacks (grant/move/release), never during
   render; the lint rule flags the lazy initializer conservatively. */
import {
  Animated,
  ActivityIndicator,
  PanResponder,
  Pressable,
  StyleSheet,
  Text,
  useWindowDimensions,
  View,
} from 'react-native';
import { useMemo, useRef, useState } from 'react';

import type { EventDTO } from '../api/types';
import {
  formatEventDateShort,
  formatPrice,
  statusColor,
  statusLabel,
  venueLine,
} from '../lib/format';
import type { SortMode } from '../lib/filters';

export const PEEK_HEIGHT = 220;

interface EventsSheetProps {
  events: EventDTO[];
  loading: boolean;
  error: string | null;
  sort: SortMode;
  onToggleSort: () => void;
  onSelectEvent: (event: EventDTO) => void;
  onRefresh: () => void;
  /** Reports the snap height (dp) whenever the sheet settles, so overlays can avoid it. */
  onSnapChange?: (height: number) => void;
}

/**
 * Draggable bottom sheet (no external gesture dependencies): drag the handle
 * or tap it to expand/collapse between the snap heights.
 */
export function EventsSheet({
  events,
  loading,
  error,
  sort,
  onToggleSort,
  onSelectEvent,
  onRefresh,
  onSnapChange,
}: EventsSheetProps) {
  const { height: windowHeight } = useWindowDimensions();
  const snaps = useMemo(
    () => [
      PEEK_HEIGHT,
      Math.round(windowHeight * 0.5),
      Math.round(windowHeight * 0.88),
    ],
    [windowHeight],
  );

  // Lazy state initializers give stable identities without reading refs
  // during render (required by the react-hooks/refs lint rule).
  const [animatedHeight] = useState(() => new Animated.Value(PEEK_HEIGHT));
  const dragStartHeight = useRef(PEEK_HEIGHT);

  const [panResponder] = useState(() =>
    PanResponder.create({
      onStartShouldSetPanResponder: () => true,
      onMoveShouldSetPanResponder: (_, gesture) => Math.abs(gesture.dy) > 4,
      onPanResponderGrant: () => {
        animatedHeight.stopAnimation((value) => {
          dragStartHeight.current = value;
        });
      },
      onPanResponderMove: (_, gesture) => {
        animatedHeight.setValue(
          clamp(dragStartHeight.current - gesture.dy, snaps[0], snaps[2]),
        );
      },
      onPanResponderRelease: (_, gesture) => {
        const projected = dragStartHeight.current - gesture.dy - gesture.vy * 90;
        const target = nearestSnap(projected, snaps);
        onSnapChange?.(target);
        Animated.spring(animatedHeight, {
          toValue: target,
          speed: 18,
          bounciness: 4,
          useNativeDriver: false,
        }).start();
      },
    }),
  );

  const toggleExpanded = () => {
    animatedHeight.stopAnimation((value) => {
      const target = value > snaps[0] + 24 ? snaps[0] : snaps[1];
      onSnapChange?.(target);
      Animated.spring(animatedHeight, {
        toValue: target,
        speed: 18,
        bounciness: 4,
        useNativeDriver: false,
      }).start();
    });
  };

  const eventCountLabel = loading
    ? 'Caricamento…'
    : events.length === 1
      ? '1 evento'
      : `${events.length} eventi`;

  return (
    <Animated.View style={[styles.sheet, { height: animatedHeight }]}>
      {/* Drag strip: the PanResponder claims every touch here, so no
          touchable children live inside it. */}
      <View {...panResponder.panHandlers} style={styles.dragStrip}>
        <View style={styles.handleBar} />
      </View>
      <View style={styles.headerRow}>
        <Pressable onPress={toggleExpanded} style={styles.countArea}>
          <Text style={styles.count}>{eventCountLabel}</Text>
        </Pressable>
        <Pressable style={styles.sortButton} onPress={onToggleSort}>
          <Text style={styles.sortText}>
            {sort === 'soonest' ? 'Ordina: presto' : 'Ordina: vicini'}
          </Text>
        </Pressable>
      </View>

      {error ? (
        <View style={styles.messageBox}>
          <Text style={styles.messageText}>{error}</Text>
          <Pressable style={styles.retryButton} onPress={onRefresh}>
            <Text style={styles.retryText}>Riprova</Text>
          </Pressable>
        </View>
      ) : events.length === 0 ? (
        <View style={styles.messageBox}>
          {loading ? (
            <ActivityIndicator color="#B7C7DB" />
          ) : (
            <Text style={styles.messageText}>Nessun evento trovato.</Text>
          )}
        </View>
      ) : (
        <Animated.FlatList
          data={events}
          keyExtractor={(event) => event.id}
          renderItem={({ item }) => (
            <EventRow event={item} onSelect={onSelectEvent} />
          )}
          contentContainerStyle={styles.listContent}
        />
      )}
    </Animated.View>
  );
}

function EventRow({
  event,
  onSelect,
}: {
  event: EventDTO;
  onSelect: (event: EventDTO) => void;
}) {
  return (
    <Pressable style={styles.row} onPress={() => onSelect(event)}>
      <View style={styles.rowMain}>
        <Text style={styles.rowTitle} numberOfLines={1}>
          {event.title}
        </Text>
        <Text style={styles.rowMeta} numberOfLines={1}>
          {venueLine(event)}
        </Text>
        <Text style={styles.rowDate}>{formatEventDateShort(event.starts_at)}</Text>
      </View>
      <View style={styles.rowSide}>
        <Text style={styles.rowPrice}>{formatPrice(event)}</Text>
        {event.status !== 'scheduled' && (
          <Text style={[styles.rowStatus, { color: statusColor(event.status) }]}>
            {statusLabel(event.status)}
          </Text>
        )}
      </View>
    </Pressable>
  );
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}

function nearestSnap(value: number, snaps: number[]): number {
  return snaps.reduce((best, snap) =>
    Math.abs(snap - value) < Math.abs(best - value) ? snap : best,
  );
}

const styles = StyleSheet.create({
  sheet: {
    backgroundColor: '#0E2340',
    borderTopLeftRadius: 20,
    borderTopRightRadius: 20,
    bottom: 0,
    elevation: 12,
    left: 0,
    position: 'absolute',
    right: 0,
    shadowColor: '#000000',
    shadowOpacity: 0.4,
    shadowRadius: 12,
  },
  handleArea: {
    paddingHorizontal: 16,
    paddingTop: 8,
  },
  dragStrip: {
    alignItems: 'center',
    paddingTop: 10,
  },
  handleBar: {
    alignSelf: 'center',
    backgroundColor: '#3D5480',
    borderRadius: 3,
    height: 6,
    marginBottom: 10,
    width: 44,
  },
  headerRow: {
    alignItems: 'center',
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingBottom: 10,
    paddingHorizontal: 16,
  },
  countArea: {
    flex: 1,
  },
  count: {
    color: '#FFFFFF',
    fontSize: 16,
    fontWeight: '700',
  },
  sortButton: {
    backgroundColor: 'rgba(255, 255, 255, 0.10)',
    borderRadius: 14,
    paddingHorizontal: 12,
    paddingVertical: 5,
  },
  sortText: {
    color: '#DCE6F5',
    fontSize: 13,
  },
  listContent: {
    paddingBottom: 32,
    paddingHorizontal: 16,
  },
  row: {
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: '#1D3A61',
    flexDirection: 'row',
    gap: 12,
    paddingVertical: 12,
  },
  rowMain: {
    flex: 1,
    gap: 2,
  },
  rowTitle: {
    color: '#FFFFFF',
    fontSize: 15,
    fontWeight: '600',
  },
  rowMeta: {
    color: '#B7C7DB',
    fontSize: 13,
  },
  rowDate: {
    color: '#8FA3C4',
    fontSize: 13,
  },
  rowSide: {
    alignItems: 'flex-end',
    gap: 4,
    justifyContent: 'center',
    maxWidth: 110,
  },
  rowPrice: {
    color: '#DCE6F5',
    fontSize: 13,
    fontWeight: '600',
    textAlign: 'right',
  },
  rowStatus: {
    fontSize: 12,
    fontWeight: '600',
    textAlign: 'right',
  },
  messageBox: {
    alignItems: 'center',
    gap: 12,
    padding: 24,
  },
  messageText: {
    color: '#B7C7DB',
    fontSize: 14,
    textAlign: 'center',
  },
  retryButton: {
    backgroundColor: '#E11D48',
    borderRadius: 14,
    paddingHorizontal: 16,
    paddingVertical: 8,
  },
  retryText: {
    color: '#FFFFFF',
    fontWeight: '600',
  },
});
