import { useMemo, useState } from "react";
import {
  GoogleMap,
  InfoWindowF,
  MarkerF,
  useJsApiLoader,
} from "@react-google-maps/api";


export interface MapMarker {
  id: string;
  lat: number;
  lng: number;
  title: string;
  kind: "user" | "shop";
  content?: {
    subtitle?: string;
    meta?: string;
    href?: string;
    actionLabel?: string;
  };
}

interface MapProps {
  markers: MapMarker[];
  heightClassName?: string;
  activeMarkerId?: string | null;
  center?: { lat: number; lng: number };
  zoom?: number;
}

function iconForMarker(kind: MapMarker["kind"], active: boolean): google.maps.Symbol {
  const fillColor =
    kind === "user" ? "#2563eb" : active ? "#c73e2d" : "#dd6b20";

  return {
    path: google.maps.SymbolPath.CIRCLE,
    fillColor,
    fillOpacity: 1,
    strokeColor: "#ffffff",
    strokeWeight: 2,
    scale: kind === "user" ? 8 : 9,
  };
}

export function Map({
  markers,
  heightClassName = "h-[250px] md:h-[420px]",
  activeMarkerId = null,
  center,
  zoom = 13,
}: MapProps) {
  const apiKey = import.meta.env.VITE_GOOGLE_MAPS_API_KEY as string | undefined;
  const [selectedMarkerId, setSelectedMarkerId] = useState<string | null>(activeMarkerId);
  const { isLoaded, loadError } = useJsApiLoader({
    id: "prenota-locale-google-maps",
    googleMapsApiKey: apiKey || "",
  });

  const resolvedMarkers = useMemo(
    () => markers.filter((marker) => Number.isFinite(marker.lat) && Number.isFinite(marker.lng)),
    [markers],
  );

  const mapCenter = useMemo(() => {
    if (center) {
      return center;
    }
    if (resolvedMarkers.length > 0) {
      return { lat: resolvedMarkers[0].lat, lng: resolvedMarkers[0].lng };
    }
    return { lat: 42.1027, lng: 12.1741 };
  }, [center, resolvedMarkers]);

  const selectedMarker =
    resolvedMarkers.find((marker) => marker.id === selectedMarkerId) || null;

  if (!apiKey) {
    return (
      <div className={`rounded-[24px] border border-dashed border-ink/15 bg-white p-6 text-sm text-ink/65 ${heightClassName}`}>
        Configurazione Google Maps mancante: imposta <code>VITE_GOOGLE_MAPS_API_KEY</code>.
      </div>
    );
  }

  if (loadError) {
    return (
      <div className={`rounded-[24px] border border-dashed border-ink/15 bg-white p-6 text-sm text-ink/65 ${heightClassName}`}>
        Impossibile caricare la mappa.
      </div>
    );
  }

  if (!isLoaded) {
    return (
      <div className={`animate-pulse rounded-[24px] border border-ink/10 bg-sand ${heightClassName}`} />
    );
  }

  return (
    <div className={`overflow-hidden rounded-[24px] border border-ink/10 shadow-[0_16px_40px_rgba(24,33,39,0.06)] ${heightClassName}`}>
      <GoogleMap
        mapContainerClassName="h-full w-full"
        center={mapCenter}
        zoom={zoom}
        options={{
          disableDefaultUI: true,
          zoomControl: true,
          gestureHandling: "greedy",
          clickableIcons: false,
        }}
      >
        {resolvedMarkers.map((marker) => (
          <MarkerF
            key={marker.id}
            position={{ lat: marker.lat, lng: marker.lng }}
            title={marker.title}
            icon={iconForMarker(marker.kind, marker.id === activeMarkerId)}
            onClick={() => setSelectedMarkerId(marker.id)}
          />
        ))}

        {selectedMarker ? (
          <InfoWindowF
            position={{ lat: selectedMarker.lat, lng: selectedMarker.lng }}
            onCloseClick={() => setSelectedMarkerId(null)}
          >
            <div className="max-w-[220px] pr-2">
              <p className="text-sm font-semibold text-ink">{selectedMarker.title}</p>
              {selectedMarker.content?.subtitle ? (
                <p className="mt-1 text-xs text-ink/70">{selectedMarker.content.subtitle}</p>
              ) : null}
              {selectedMarker.content?.meta ? (
                <p className="mt-1 text-xs font-medium text-clay">{selectedMarker.content.meta}</p>
              ) : null}
              {selectedMarker.content?.href ? (
                <a
                  href={selectedMarker.content.href}
                  className="mt-3 inline-flex text-xs font-semibold text-clay"
                >
                  {selectedMarker.content.actionLabel || "Apri"}
                </a>
              ) : null}
            </div>
          </InfoWindowF>
        ) : null}
      </GoogleMap>
    </div>
  );
}
