import Mapbox from '@rnmapbox/maps';
import { StatusBar } from 'expo-status-bar';
import { StyleSheet, Text, View } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { EventMapScreen } from './src/discovery/EventMapScreen';
import { MAPBOX_TOKEN } from './src/config/env';
import { SessionProvider } from './src/session/SessionContext';

if (MAPBOX_TOKEN) {
  Mapbox.setAccessToken(MAPBOX_TOKEN);
}

export default function App() {
  if (!MAPBOX_TOKEN) {
    return (
      <View style={styles.fallback}>
        <Text style={styles.title}>Eventi Campania</Text>
        <Text style={styles.message}>
          Configura EXPO_PUBLIC_MAPBOX_TOKEN in .env.local per mostrare la mappa.
        </Text>
        <StatusBar style="light" />
      </View>
    );
  }

  return (
    <View style={styles.container}>
      <SafeAreaProvider>
        <SessionProvider>
          <EventMapScreen />
        </SessionProvider>
      </SafeAreaProvider>
      <StatusBar style="auto" />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0B1F3A',
  },
  fallback: {
    flex: 1,
    backgroundColor: '#0B1F3A',
    alignItems: 'center',
    justifyContent: 'center',
    padding: 24,
  },
  title: {
    color: '#FFFFFF',
    fontSize: 28,
    fontWeight: '700',
    marginBottom: 8,
  },
  message: {
    color: '#B7C7DB',
    fontSize: 16,
    textAlign: 'center',
  },
});
