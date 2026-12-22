import * as SecureStore from 'expo-secure-store';
import { createContext, useContext, useEffect, useMemo, useState } from 'react';
import type { ReactNode } from 'react';

import type { AuthSession } from '../api/auth';

const STORAGE_KEY = 'events-session';

interface SessionContextValue {
  /** False until a previously stored session (if any) has been restored. */
  ready: boolean;
  session: AuthSession | null;
  /** Persists the session to secure storage; null signs out. */
  setSession: (session: AuthSession | null) => void;
}

const SessionContext = createContext<SessionContextValue | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const [session, setSessionState] = useState<AuthSession | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let active = true;
    SecureStore.getItemAsync(STORAGE_KEY)
      .then((stored) => {
        if (!active || !stored) {
          return;
        }
        try {
          setSessionState(JSON.parse(stored) as AuthSession);
        } catch {
          // corrupted entry: ignore and stay signed out
        }
      })
      .catch(() => undefined)
      .finally(() => {
        if (active) {
          setReady(true);
        }
      });
    return () => {
      active = false;
    };
  }, []);

  const value = useMemo<SessionContextValue>(
    () => ({
      ready,
      session,
      setSession: (next) => {
        setSessionState(next);
        if (next) {
          void SecureStore.setItemAsync(STORAGE_KEY, JSON.stringify(next)).catch(
            () => undefined,
          );
        } else {
          void SecureStore.deleteItemAsync(STORAGE_KEY).catch(() => undefined);
        }
      },
    }),
    [ready, session],
  );

  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession(): SessionContextValue {
  const context = useContext(SessionContext);
  if (!context) {
    throw new Error('useSession must be used within SessionProvider');
  }
  return context;
}
