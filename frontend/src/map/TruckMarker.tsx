import L from "leaflet";
import { useEffect, useRef } from "react";
import { useMap } from "react-leaflet";
import { animate } from "../lib/animate";
import type { Route } from "../types";
import { HOUR_ANIMATION_MS } from "./heatLayer";
import { truckPosition } from "./truck";

const ICON = L.divIcon({
  className: "",
  iconSize: [44, 44],
  html: `<span class="truck"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 5h12v11H2zM15 8h4l3 4v4h-7z"/><circle cx="6.5" cy="17.5" r="2.2"/><circle cx="18" cy="17.5" r="2.2"/></svg></span>`,
});

interface Props {
  route: Route;
  departure: string;
  hour: number;
}

/** Drives along the route as the forecast time changes. */
export function TruckMarker({ route, departure, hour }: Props) {
  const map = useMap();
  const marker = useRef<L.Marker>(null);
  const shownHour = useRef(0);

  useEffect(() => {
    const start = truckPosition(route, departure, shownHour.current);
    // Not clickable, so the checkpoints underneath still are.
    const truck = L.marker(start, { icon: ICON, interactive: false, zIndexOffset: 1000 });
    marker.current = truck.addTo(map);
    return () => {
      truck.remove();
    };
  }, [map, route, departure]);

  useEffect(() => {
    const from = shownHour.current;
    if (from === hour) return;
    return animate(HOUR_ANIMATION_MS, (progress) => {
      shownHour.current = from + (hour - from) * progress;
      marker.current?.setLatLng(truckPosition(route, departure, shownHour.current));
    });
  }, [route, departure, hour]);

  return null;
}
