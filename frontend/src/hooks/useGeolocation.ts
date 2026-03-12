import { useEffect, useState } from "react";


export interface Coordinates {
  latitude: number;
  longitude: number;
}

interface UseGeolocationResult {
  coordinates: Coordinates | null;
  loading: boolean;
  error: string | null;
  requestLocation: () => void;
  setManualCoordinates: (coordinates: Coordinates) => void;
}

export function useGeolocation(initialCoordinates?: Coordinates | null): UseGeolocationResult {
  const [coordinates, setCoordinates] = useState<Coordinates | null>(initialCoordinates || null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (initialCoordinates?.latitude && initialCoordinates?.longitude) {
      setCoordinates(initialCoordinates);
    }
  }, [initialCoordinates?.latitude, initialCoordinates?.longitude]);

  function requestLocation() {
    if (!("geolocation" in navigator)) {
      setError("Geolocalizzazione non supportata da questo dispositivo.");
      return;
    }

    setLoading(true);
    setError(null);
    navigator.geolocation.getCurrentPosition(
      (position) => {
        setCoordinates({
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
        });
        setLoading(false);
      },
      () => {
        setError("Posizione non disponibile. Puoi inserirla manualmente.");
        setLoading(false);
      },
      {
        enableHighAccuracy: true,
        timeout: 10000,
        maximumAge: 300000,
      },
    );
  }

  function setManualCoordinates(nextCoordinates: Coordinates) {
    setCoordinates(nextCoordinates);
    setError(null);
  }

  return {
    coordinates,
    loading,
    error,
    requestLocation,
    setManualCoordinates,
  };
}
