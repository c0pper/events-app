import { API_URL } from '../config/env';
import type { EventDTO } from './types';

const BASE = `${API_URL}/api/v1`;

function url(path: string, params?: URLSearchParams): string {
  const query = params?.toString();
  return `${BASE}${path}${query ? `?${query}` : ''}`;
}

export async function fetchEvents(
  params: URLSearchParams,
  signal?: AbortSignal,
): Promise<EventDTO[]> {
  const response = await fetch(url('/events', params), {
    signal,
    headers: { Accept: 'application/json' },
  });
  if (!response.ok) {
    throw new Error(`Impossibile caricare gli eventi (HTTP ${response.status})`);
  }
  return (await response.json()) as EventDTO[];
}

export async function fetchEvent(id: string, signal?: AbortSignal): Promise<EventDTO> {
  const response = await fetch(url(`/events/${id}`), {
    signal,
    headers: { Accept: 'application/json' },
  });
  if (!response.ok) {
    throw new Error(`Impossibile caricare l'evento (HTTP ${response.status})`);
  }
  return (await response.json()) as EventDTO;
}

/** Records an anonymous aggregate click, then the caller opens the URL. */
export async function recordTicketClick(linkId: string): Promise<number> {
  const response = await fetch(url(`/events/${linkId}/click`), { method: 'POST' });
  if (!response.ok) {
    throw new Error(`Click non registrato (HTTP ${response.status})`);
  }
  const body = (await response.json()) as { click_count: number };
  return body.click_count;
}
