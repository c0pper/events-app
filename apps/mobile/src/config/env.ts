// Expo inlines statically referenced EXPO_PUBLIC_* variables at build time.
// This value is a public Mapbox token and is safe to ship in the app bundle.
export const MAPBOX_TOKEN = process.env.EXPO_PUBLIC_MAPBOX_TOKEN ?? '';

// Base URL of the events API, without a trailing slash.
export const API_URL = process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000';
