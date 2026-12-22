import type { EventDTO } from '../api/types';
import { ROME } from './presets';

const STATUS_LABELS: Record<string, string> = {
  scheduled: 'In programma',
  cancelled: 'Cancellato',
  postponed: 'Rimandato',
  sold_out: 'Esaurito',
  ended: 'Concluso',
};

const STATUS_COLORS: Record<string, string> = {
  scheduled: '#22C55E',
  cancelled: '#EF4444',
  postponed: '#F59E0B',
  sold_out: '#EC4899',
  ended: '#94A3B8',
};

export function statusLabel(status: string): string {
  return STATUS_LABELS[status] ?? status;
}

export function statusColor(status: string): string {
  return STATUS_COLORS[status] ?? '#94A3B8';
}

function itFormat(iso: string, options: Intl.DateTimeFormatOptions): string {
  return new Intl.DateTimeFormat('it-IT', { timeZone: ROME, ...options }).format(
    new Date(iso),
  );
}

/** "sab 26 dic · 21:00" — compact line for list rows. */
export function formatEventDateShort(iso: string): string {
  const day = itFormat(iso, {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
  });
  const time = itFormat(iso, { hour: '2-digit', minute: '2-digit' });
  return `${day} · ${time}`;
}

/** "sabato 26 dicembre · 21:00" — for the detail screen. */
export function formatEventDateLong(iso: string): string {
  const day = itFormat(iso, {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
  });
  const time = itFormat(iso, { hour: '2-digit', minute: '2-digit' });
  return `${day} · ${time}`;
}

function euro(value: number): string {
  return Number.isInteger(value) ? String(value) : value.toFixed(2);
}

export function formatPrice(
  event: Pick<
    EventDTO,
    'price_type' | 'price_min' | 'price_max' | 'price_note'
  >,
): string {
  if (event.price_type === 'free') {
    return 'Ingresso libero';
  }
  const min = Number(event.price_min);
  const max = Number(event.price_max);
  if (Number.isFinite(min) && Number.isFinite(max) && max > min) {
    return `€${euro(min)}–€${euro(max)}`;
  }
  if (Number.isFinite(min) && min > 0) {
    return `da €${euro(min)}`;
  }
  return event.price_note ?? 'Biglietti';
}

/** "Circolo Arci Neon · Napoli" or a graceful fallback. */
export function venueLine(event: Pick<EventDTO, 'venue'>): string {
  const venue = event.venue;
  if (!venue) {
    return 'Luogo da definire';
  }
  return [venue.name, venue.city].filter(Boolean).join(' · ');
}

export function venueAddress(event: Pick<EventDTO, 'venue'>): string | null {
  const venue = event.venue;
  if (!venue?.address) {
    return null;
  }
  return [venue.address, venue.city, venue.province].filter(Boolean).join(', ');
}
