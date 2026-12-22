import { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Modal,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import {
  ApiError,
  listFollowedVenues,
  listSavedEvents,
  signin,
  signup,
  unfollowVenue,
  unsaveEvent,
} from '../api/auth';
import type { AuthSession } from '../api/auth';
import type { EventDTO, VenueDTO } from '../api/types';
import { formatEventDateShort } from '../lib/format';
import { useSession } from '../session/SessionContext';

interface ProfileModalProps {
  visible: boolean;
  onClose: () => void;
  /** Tell the map screen to reload its saved/followed id sets. */
  onSavedChanged: () => void;
  onFollowedChanged: () => void;
}

export function ProfileModal({
  visible,
  onClose,
  onSavedChanged,
  onFollowedChanged,
}: ProfileModalProps) {
  const { session } = useSession();
  const insets = useSafeAreaInsets();

  return (
    <Modal
      visible={visible}
      animationType="slide"
      onRequestClose={onClose}
    >
      <View style={[styles.modal, { paddingTop: 16 + insets.top }]}>
        <View style={styles.headerRow}>
          <Text style={styles.title}>Area personale</Text>
          <Pressable onPress={onClose} style={styles.closeButton}>
            <Text style={styles.closeText}>Chiudi</Text>
          </Pressable>
        </View>
        <ScrollView
          style={styles.scroll}
          contentContainerStyle={styles.content}
          keyboardShouldPersistTaps="handled"
        >
          {session ? (
            <SavedAndFollowed
              onSavedChanged={onSavedChanged}
              onFollowedChanged={onFollowedChanged}
            />
          ) : (
            <AuthForm />
          )}
        </ScrollView>
      </View>
    </Modal>
  );
}

// --- Sign in / sign up ---------------------------------------------------------

function AuthForm() {
  const { setSession } = useSession();
  const [mode, setMode] = useState<'signin' | 'signup'>('signin');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      if (mode === 'signup') {
        await signup(email.trim(), password);
        setNotice(
          "Controlla la tua email per verificare l'indirizzo, poi accedi.",
        );
      } else {
        setSession(await signin(email.trim(), password));
      }
    } catch (cause) {
      setError(
        cause instanceof ApiError ? cause.message : 'Errore di rete inatteso.',
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <View style={styles.form}>
      <View style={styles.modeRow}>
        <Pressable
          style={[styles.modeChip, mode === 'signin' && styles.modeChipActive]}
          onPress={() => setMode('signin')}
        >
          <Text
            style={[styles.modeText, mode === 'signin' && styles.modeTextActive]}
          >
            Accedi
          </Text>
        </Pressable>
        <Pressable
          style={[styles.modeChip, mode === 'signup' && styles.modeChipActive]}
          onPress={() => setMode('signup')}
        >
          <Text
            style={[styles.modeText, mode === 'signup' && styles.modeTextActive]}
          >
            Registrati
          </Text>
        </Pressable>
      </View>

      <Text style={styles.label}>Email</Text>
      <TextInput
        style={styles.input}
        value={email}
        onChangeText={setEmail}
        autoCapitalize="none"
        autoComplete="email"
        inputMode="email"
        placeholder="nome@example.com"
        placeholderTextColor="#8FA3C4"
      />
      <Text style={styles.label}>Password</Text>
      <TextInput
        style={styles.input}
        value={password}
        onChangeText={setPassword}
        secureTextEntry
        placeholder="Almeno 8 caratteri"
        placeholderTextColor="#8FA3C4"
      />

      {error ? <Text style={styles.error}>{error}</Text> : null}
      {notice ? <Text style={styles.notice}>{notice}</Text> : null}

      <Pressable
        style={[styles.cta, busy && styles.ctaDisabled]}
        onPress={submit}
        disabled={busy}
      >
        <Text style={styles.ctaText}>
          {busy ? 'Attendere…' : mode === 'signin' ? 'Accedi' : 'Crea account'}
        </Text>
      </Pressable>

      <Text style={styles.hint}>
        La navigazione resta anonima: l&apos;account serve solo per salvare
        eventi e seguire i locali.
      </Text>
    </View>
  );
}

// --- Saved / followed lists ----------------------------------------------------

function SavedAndFollowed({
  onSavedChanged,
  onFollowedChanged,
}: {
  onSavedChanged: () => void;
  onFollowedChanged: () => void;
}) {
  const { session, setSession } = useSession();
  const [tab, setTab] = useState<'saved' | 'followed'>('saved');
  const [saved, setSaved] = useState<EventDTO[]>([]);
  const [followed, setFollowed] = useState<VenueDTO[]>([]);
  const [loadedFor, setLoadedFor] = useState<AuthSession | null>(null);
  const loading = loadedFor !== session;

  useEffect(() => {
    if (!session) {
      return;
    }
    let active = true;
    Promise.all([listSavedEvents(session), listFollowedVenues(session)])
      .then(([events, venues]) => {
        if (!active) return;
        setSaved(events);
        setFollowed(venues);
        setLoadedFor(session);
      })
      .catch((cause: unknown) => {
        if (cause instanceof ApiError && cause.status === 401) {
          setSession(null);
        }
      });
    return () => {
      active = false;
    };
  }, [session, setSession]);

  const removeSaved = async (eventId: string) => {
    if (!session) {
      return;
    }
    try {
      await unsaveEvent(session, eventId);
      setSaved((rows) => rows.filter((event) => event.id !== eventId));
      onSavedChanged();
    } catch (cause) {
      if (cause instanceof ApiError && cause.status === 401) {
        setSession(null);
      }
    }
  };

  const removeFollowed = async (venueId: string) => {
    if (!session) {
      return;
    }
    try {
      await unfollowVenue(session, venueId);
      setFollowed((rows) => rows.filter((venue) => venue.id !== venueId));
      onFollowedChanged();
    } catch (cause) {
      if (cause instanceof ApiError && cause.status === 401) {
        setSession(null);
      }
    }
  };

  return (
    <View style={styles.lists}>
      <View style={styles.modeRow}>
        <Pressable
          style={[styles.modeChip, tab === 'saved' && styles.modeChipActive]}
          onPress={() => setTab('saved')}
        >
          <Text style={[styles.modeText, tab === 'saved' && styles.modeTextActive]}>
            Salvate ({saved.length})
          </Text>
        </Pressable>
        <Pressable
          style={[styles.modeChip, tab === 'followed' && styles.modeChipActive]}
          onPress={() => setTab('followed')}
        >
          <Text
            style={[styles.modeText, tab === 'followed' && styles.modeTextActive]}
          >
            Seguiti ({followed.length})
          </Text>
        </Pressable>
      </View>

      {loading ? (
        <View style={styles.emptyBox}>
          <ActivityIndicator color="#B7C7DB" />
        </View>
      ) : tab === 'saved' ? (
        saved.length === 0 ? (
          <Text style={styles.empty}>Nessun evento salvato.</Text>
        ) : (
          saved.map((event) => (
            <View key={event.id} style={styles.itemRow}>
              <View style={styles.itemMain}>
                <Text style={styles.itemTitle} numberOfLines={1}>
                  {event.title}
                </Text>
                <Text style={styles.itemMeta}>
                  {formatEventDateShort(event.starts_at)}
                </Text>
              </View>
              <Pressable
                style={styles.removeButton}
                onPress={() => removeSaved(event.id)}
              >
                <Text style={styles.removeText}>Rimuovi</Text>
              </Pressable>
            </View>
          ))
        )
      ) : followed.length === 0 ? (
        <Text style={styles.empty}>Nessun locale seguito.</Text>
      ) : (
        followed.map((venue) => (
          <View key={venue.id} style={styles.itemRow}>
            <View style={styles.itemMain}>
              <Text style={styles.itemTitle} numberOfLines={1}>
                {venue.name}
              </Text>
              <Text style={styles.itemMeta}>
                {[venue.city, venue.province].filter(Boolean).join(' · ')}
              </Text>
            </View>
            <Pressable
              style={styles.removeButton}
              onPress={() => removeFollowed(venue.id)}
            >
              <Text style={styles.removeText}>Rimuovi</Text>
            </Pressable>
          </View>
        ))
      )}

      <Pressable style={styles.signOutButton} onPress={() => setSession(null)}>
        <Text style={styles.signOutText}>Esci</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  modal: {
    backgroundColor: '#0B1F3A',
    flex: 1,
    paddingTop: 16,
  },
  headerRow: {
    alignItems: 'center',
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 8,
    paddingHorizontal: 20,
  },
  title: {
    color: '#FFFFFF',
    fontSize: 22,
    fontWeight: '700',
  },
  closeButton: {
    backgroundColor: 'rgba(255, 255, 255, 0.10)',
    borderRadius: 16,
    paddingHorizontal: 14,
    paddingVertical: 8,
  },
  closeText: {
    color: '#DCE6F5',
    fontWeight: '600',
  },
  scroll: {
    flex: 1,
  },
  content: {
    padding: 20,
    paddingBottom: 48,
  },
  form: {
    gap: 6,
  },
  modeRow: {
    flexDirection: 'row',
    gap: 8,
    marginBottom: 14,
  },
  modeChip: {
    backgroundColor: 'rgba(255, 255, 255, 0.10)',
    borderRadius: 16,
    flex: 1,
    paddingHorizontal: 14,
    paddingVertical: 8,
  },
  modeChipActive: {
    backgroundColor: '#E11D48',
  },
  modeText: {
    color: '#DCE6F5',
    textAlign: 'center',
  },
  modeTextActive: {
    color: '#FFFFFF',
    fontWeight: '600',
  },
  label: {
    color: '#8FA3C4',
    fontSize: 12,
    fontWeight: '600',
    marginTop: 10,
    textTransform: 'uppercase',
  },
  input: {
    backgroundColor: 'rgba(255, 255, 255, 0.10)',
    borderRadius: 12,
    color: '#FFFFFF',
    fontSize: 15,
    paddingHorizontal: 14,
    paddingVertical: 10,
  },
  error: {
    color: '#F87171',
    marginTop: 10,
  },
  notice: {
    color: '#22C55E',
    marginTop: 10,
  },
  cta: {
    alignItems: 'center',
    backgroundColor: '#E11D48',
    borderRadius: 14,
    marginTop: 18,
    paddingVertical: 14,
  },
  ctaDisabled: {
    opacity: 0.6,
  },
  ctaText: {
    color: '#FFFFFF',
    fontSize: 16,
    fontWeight: '700',
  },
  hint: {
    color: '#8FA3C4',
    fontSize: 13,
    lineHeight: 19,
    marginTop: 16,
    textAlign: 'center',
  },
  lists: {
    gap: 8,
  },
  emptyBox: {
    alignItems: 'center',
    padding: 24,
  },
  empty: {
    color: '#B7C7DB',
    padding: 24,
    textAlign: 'center',
  },
  itemRow: {
    alignItems: 'center',
    borderBottomColor: '#1D3A61',
    borderBottomWidth: StyleSheet.hairlineWidth,
    flexDirection: 'row',
    gap: 12,
    paddingVertical: 12,
  },
  itemMain: {
    flex: 1,
    gap: 2,
  },
  itemTitle: {
    color: '#FFFFFF',
    fontSize: 15,
    fontWeight: '600',
  },
  itemMeta: {
    color: '#8FA3C4',
    fontSize: 13,
  },
  removeButton: {
    backgroundColor: 'rgba(255, 255, 255, 0.10)',
    borderRadius: 12,
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  removeText: {
    color: '#DCE6F5',
    fontSize: 13,
  },
  signOutButton: {
    alignItems: 'center',
    borderColor: '#1D3A61',
    borderRadius: 12,
    borderWidth: 1,
    marginTop: 24,
    paddingVertical: 12,
  },
  signOutText: {
    color: '#B7C7DB',
    fontWeight: '600',
  },
});
