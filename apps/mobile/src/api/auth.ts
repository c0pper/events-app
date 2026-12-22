import { API_URL } from '../config/env';
import type { EventDTO, VenueDTO } from './types';

const BASE = `${API_URL}/api/v1`;

/** Raised on non-2xx API responses; `message` is user-presentable Italian. */
export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

export interface AuthSession {
  access_token: string;
  refresh_token: string;
}

async function detailOf(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: string };
    if (body.detail) {
      return body.detail;
    }
  } catch {
    // non-JSON error body
  }
  return `Errore di rete (HTTP ${response.status})`;
}

async function throwApiError(response: Response): Promise<never> {
  throw new ApiError(await detailOf(response), response.status);
}

function withAuth(session: AuthSession, init: RequestInit = {}): RequestInit {
  return {
    ...init,
    headers: {
      Accept: 'application/json',
      Authorization: `Bearer ${session.access_token}`,
      ...init.headers,
    },
  };
}

export async function signup(email: string, password: string): Promise<void> {
  const response = await fetch(`${BASE}/auth/signup`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  });
  if (response.status === 409) {
    throw new ApiError('Email già registrata.', 409);
  }
  if (!response.ok) {
    await throwApiError(response);
  }
}

export async function signin(email: string, password: string): Promise<AuthSession> {
  const response = await fetch(`${BASE}/auth/signin`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  });
  if (response.status === 401) {
    throw new ApiError('Email o password non validi.', 401);
  }
  if (response.status === 403) {
    throw new ApiError('Prima verifica il tuo indirizzo email.', 403);
  }
  if (!response.ok) {
    await throwApiError(response);
  }
  return (await response.json()) as AuthSession;
}

// --- Saved events / followed venues -------------------------------------------

export async function listSavedEvents(session: AuthSession): Promise<EventDTO[]> {
  const response = await fetch(`${BASE}/me/saved-events`, withAuth(session));
  if (!response.ok) {
    await throwApiError(response);
  }
  return (await response.json()) as EventDTO[];
}

export async function saveEvent(session: AuthSession, eventId: string): Promise<void> {
  const response = await fetch(
    `${BASE}/me/saved-events/${eventId}`,
    withAuth(session, { method: 'POST' }),
  );
  if (!response.ok) {
    await throwApiError(response);
  }
}

export async function unsaveEvent(session: AuthSession, eventId: string): Promise<void> {
  const response = await fetch(
    `${BASE}/me/saved-events/${eventId}`,
    withAuth(session, { method: 'DELETE' }),
  );
  if (!response.ok) {
    await throwApiError(response);
  }
}

export async function listFollowedVenues(session: AuthSession): Promise<VenueDTO[]> {
  const response = await fetch(`${BASE}/me/followed-venues`, withAuth(session));
  if (!response.ok) {
    await throwApiError(response);
  }
  return (await response.json()) as VenueDTO[];
}

export async function followVenue(
  session: AuthSession,
  venueId: string,
): Promise<void> {
  const response = await fetch(
    `${BASE}/me/followed-venues/${venueId}`,
    withAuth(session, { method: 'POST' }),
  );
  if (!response.ok) {
    await throwApiError(response);
  }
}

export async function unfollowVenue(
  session: AuthSession,
  venueId: string,
): Promise<void> {
  const response = await fetch(
    `${BASE}/me/followed-venues/${venueId}`,
    withAuth(session, { method: 'DELETE' }),
  );
  if (!response.ok) {
    await throwApiError(response);
  }
}
