import Mapbox, { Camera, MapView } from '@rnmapbox/maps';
import { Platform, StyleSheet } from 'react-native';

import { MAPBOX_TOKEN } from '../config/env';

if (MAPBOX_TOKEN) {
  Mapbox.setAccessToken(MAPBOX_TOKEN);
}

const NAPLES_CENTER: [number, number] = [14.2681, 40.8518];

export function MapSmoke() {
  return (
    <MapView
      style={styles.map}
      styleURL="mapbox://styles/mapbox/standard"
      scaleBarEnabled={false}
      logoPosition={Platform.OS === 'android' ? { bottom: 24, left: 8 } : undefined}
      attributionPosition={Platform.OS === 'android' ? { bottom: 24, right: 8 } : undefined}
    >
      <Camera
        defaultSettings={{
          centerCoordinate: NAPLES_CENTER,
          zoomLevel: 11,
          pitch: 0,
          heading: 0,
        }}
      />
    </MapView>
  );
}

const styles = StyleSheet.create({
  map: {
    flex: 1,
    width: '100%',
  },
});
