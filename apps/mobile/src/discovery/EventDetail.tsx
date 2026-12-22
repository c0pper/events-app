import { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Image,
  Linking,
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { fetchEvent, recordTicketClick } from '../api/client';
import type { EventDTO, TicketLinkDTO } from '../api/types';
import {
  formatEventDateLong,
  formatPrice,
  statusColor,
  statusLabel,
  venueAddress,
  venueLine,
} from '../lib/format';

interface EventDetailProps {
  /** The event as known from the list/pin; fresh data is fetched on open. */
  event: EventDTO | null;
  onClose: () => void;
  saved: boolean;
  following: boolean;
  onToggleSave: (event: EventDTO) => void;
  onToggleFollow: (event: EventDTO) => void;
}

export function EventDetail({
  event,
  onClose,
  saved,
  following,
  onToggleSave,
  onToggleFollow,
}: EventDetailProps) {
  if (!event) {
    return null;
  }
  // Keyed remount per event: inner state resets naturally when switching events.
  return (
    <DetailContent
      key={event.id}
      fallback={event}
      onClose={onClose}
      saved={saved}
      following={following}
      onToggleSave={onToggleSave}
      onToggleFollow={onToggleFollow}
    />
  );
}

function DetailContent({
  fallback,
  onClose,
  saved,
  following,
  onToggleSave,
  onToggleFollow,
}: {
  fallback: EventDTO;
  onClose: () => void;
  saved: boolean;
  following: boolean;
  onToggleSave: (event: EventDTO) => void;
  onToggleFollow: (event: EventDTO) => void;
}) {
  const [data, setData] = useState<EventDTO>(fallback);
  const [loading, setLoading] = useState(true);
  const [stale, setStale] = useState(false);
  const insets = useSafeAreaInsets();

  useEffect(() => {
    let active = true;
    fetchEvent(fallback.id)
      .then((fresh) => {
        if (!active) return;
        setData(fresh);
        setStale(false);
      })
      .catch(() => {
        // keep showing the list data if the refresh fails
        if (!active) return;
        setStale(true);
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, [fallback.id]);

  const primary =
    data.ticket_links.find((link) => link.is_primary) ?? data.ticket_links[0];
  const others = data.ticket_links.filter(
    (link) => primary === undefined || link.id !== primary.id,
  );

  const openLink = async (link: TicketLinkDTO) => {
    // Count the click anonymously first; a failure must never block the user.
    try {
      await recordTicketClick(link.id);
    } catch {
      // ignored
    }
    await Linking.openURL(link.url);
  };

  return (
    <Modal
      visible
      animationType="slide"
      onRequestClose={onClose}
    >
      <View style={styles.modal}>
        <ScrollView
          style={styles.scroll}
          contentContainerStyle={[
            styles.content,
            { paddingTop: 20 + insets.top },
          ]}
        >
          <Pressable onPress={onClose} style={styles.closeButton}>
            <Text style={styles.closeText}>Chiudi</Text>
          </Pressable>

          {data.image_url != null && (
            <Image source={{ uri: data.image_url }} style={styles.image} />
          )}

          <View style={styles.headerBlock}>
            <Text style={[styles.statusBadge, { color: statusColor(data.status) }]}>
              {statusLabel(data.status)}
            </Text>
            <Text style={styles.title}>{data.title}</Text>
            <Text style={styles.date}>{formatEventDateLong(data.starts_at)}</Text>
          </View>

          <View style={styles.block}>
            <Text style={styles.blockLabel}>Dove</Text>
            <Text style={styles.venue}>{venueLine(data)}</Text>
            {venueAddress(data) && (
              <Text style={styles.address}>{venueAddress(data)}</Text>
            )}
          </View>

          <View style={styles.block}>
            <Text style={styles.blockLabel}>Prezzo</Text>
            <Text style={styles.price}>{formatPrice(data)}</Text>
          </View>

          <View style={styles.actionsRow}>
            <Pressable
              style={[styles.actionButton, saved && styles.actionButtonActive]}
              onPress={() => onToggleSave(data)}
            >
              <Text style={styles.actionText}>
                {saved ? 'Salvato' : 'Salva evento'}
              </Text>
            </Pressable>
            {data.venue != null && (
              <Pressable
                style={[styles.actionButton, following && styles.actionButtonActive]}
                onPress={() => onToggleFollow(data)}
              >
                <Text style={styles.actionText}>
                  {following ? 'Locale seguito' : 'Segui il locale'}
                </Text>
              </Pressable>
            )}
          </View>

          {data.lineup_text != null && (
            <View style={styles.block}>
              <Text style={styles.blockLabel}>Lineup</Text>
              <Text style={styles.body}>{data.lineup_text}</Text>
            </View>
          )}

          {data.description != null && (
            <View style={styles.block}>
              <Text style={styles.blockLabel}>Info</Text>
              <Text style={styles.body}>{data.description}</Text>
            </View>
          )}

          {primary !== undefined && (
            <Pressable style={styles.cta} onPress={() => openLink(primary)}>
              <Text style={styles.ctaText}>Biglietti / Info</Text>
            </Pressable>
          )}

          {others.length > 0 && (
            <View style={styles.block}>
              <Text style={styles.blockLabel}>Altre fonti</Text>
              {others.map((link) => (
                <Pressable
                  key={link.id}
                  style={styles.sourceButton}
                  onPress={() => openLink(link)}
                >
                  <Text style={styles.sourceText}>
                    {link.label ?? link.source ?? link.url}
                  </Text>
                </Pressable>
              ))}
            </View>
          )}

          {loading && (
            <View style={styles.refreshRow}>
              <ActivityIndicator color="#B7C7DB" size="small" />
            </View>
          )}
          {stale && (
            <Text style={styles.staleNote}>Aggiornamento non disponibile.</Text>
          )}
        </ScrollView>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  modal: {
    backgroundColor: '#0B1F3A',
    flex: 1,
  },
  scroll: {
    flex: 1,
  },
  content: {
    padding: 20,
    paddingBottom: 48,
  },
  closeButton: {
    alignSelf: 'flex-start',
    backgroundColor: 'rgba(255, 255, 255, 0.10)',
    borderRadius: 16,
    marginBottom: 16,
    paddingHorizontal: 14,
    paddingVertical: 8,
  },
  closeText: {
    color: '#DCE6F5',
    fontWeight: '600',
  },
  image: {
    backgroundColor: '#122A4A',
    borderRadius: 16,
    height: 200,
    marginBottom: 16,
    width: '100%',
  },
  headerBlock: {
    gap: 6,
    marginBottom: 20,
  },
  statusBadge: {
    alignSelf: 'flex-start',
    backgroundColor: 'rgba(255, 255, 255, 0.08)',
    borderRadius: 10,
    fontSize: 12,
    fontWeight: '700',
    letterSpacing: 0.4,
    paddingHorizontal: 10,
    paddingVertical: 4,
    textTransform: 'uppercase',
  },
  title: {
    color: '#FFFFFF',
    fontSize: 26,
    fontWeight: '700',
  },
  date: {
    color: '#B7C7DB',
    fontSize: 16,
  },
  block: {
    marginBottom: 20,
  },
  actionsRow: {
    flexDirection: 'row',
    gap: 10,
    marginBottom: 20,
  },
  actionButton: {
    alignItems: 'center',
    backgroundColor: 'rgba(255, 255, 255, 0.10)',
    borderColor: '#1D3A61',
    borderRadius: 12,
    borderWidth: 1,
    flex: 1,
    paddingVertical: 12,
  },
  actionButtonActive: {
    backgroundColor: '#E11D48',
    borderColor: '#E11D48',
  },
  actionText: {
    color: '#DCE6F5',
    fontWeight: '600',
  },
  blockLabel: {
    color: '#8FA3C4',
    fontSize: 12,
    fontWeight: '600',
    letterSpacing: 0.4,
    marginBottom: 4,
    textTransform: 'uppercase',
  },
  venue: {
    color: '#FFFFFF',
    fontSize: 16,
    fontWeight: '600',
  },
  address: {
    color: '#B7C7DB',
    fontSize: 14,
    marginTop: 2,
  },
  price: {
    color: '#DCE6F5',
    fontSize: 16,
    fontWeight: '600',
  },
  body: {
    color: '#DCE6F5',
    fontSize: 15,
    lineHeight: 22,
  },
  cta: {
    alignItems: 'center',
    backgroundColor: '#E11D48',
    borderRadius: 14,
    marginBottom: 20,
    paddingVertical: 16,
  },
  ctaText: {
    color: '#FFFFFF',
    fontSize: 17,
    fontWeight: '700',
  },
  sourceButton: {
    borderColor: '#1D3A61',
    borderRadius: 12,
    borderWidth: 1,
    marginBottom: 8,
    paddingVertical: 12,
  },
  sourceText: {
    color: '#B7C7DB',
    textAlign: 'center',
  },
  refreshRow: {
    alignItems: 'center',
    paddingVertical: 8,
  },
  staleNote: {
    color: '#8FA3C4',
    fontSize: 12,
    textAlign: 'center',
  },
});
