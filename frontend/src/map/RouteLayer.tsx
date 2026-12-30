import L from "leaflet";
import { memo, useEffect, useMemo, useRef } from "react";
import { CircleMarker, FeatureGroup, Marker, Polyline } from "react-leaflet";
import { formatDuration } from "../lib/format";
import { RISKS, ROUTE_COLORS } from "../lib/risk";
import type { CheckpointRef, LatLon, Route } from "../types";

interface Props {
  route: Route;
  labelAt: LatLon;
  recommended: boolean;
  selected: boolean;
  dotSize: number;
  onSelectRoute: (id: Route["id"]) => void;
  onSelectCheckpoint: (checkpoint: CheckpointRef) => void;
}

export const RouteLayer = memo(function RouteLayer({
  route,
  labelAt,
  recommended,
  selected,
  dotSize,
  onSelectRoute,
  onSelectCheckpoint,
}: Props) {
  const group = useRef<L.FeatureGroup>(null);
  const color = ROUTE_COLORS[route.id];

  // Routes often share a road. The selected one has to be on top there.
  useEffect(() => {
    if (selected) group.current?.bringToFront();
  }, [selected]);

  const label = useMemo(
    () =>
      L.divIcon({
        className: "",
        iconSize: undefined,
        html: `<span class="route-label${recommended ? " is-recommended" : ""}" style="--route:${color}">
          <b>${route.id}</b><span> ${formatDuration(route.duration_minutes)}</span></span>`,
      }),
    [route, recommended, color],
  );

  const selectRoute = { click: () => onSelectRoute(route.id) };

  return (
    <>
      <FeatureGroup ref={group}>
        {recommended && (
          <Polyline
            positions={route.geometry}
            pathOptions={{ color: "#fff", weight: 10, opacity: 1 }}
            interactive={false}
          />
        )}
        <Polyline
          positions={route.geometry}
          pathOptions={{
            color,
            weight: recommended ? 6 : 4,
            opacity: recommended || selected ? 1 : 0.65,
          }}
          eventHandlers={selectRoute}
        />
        {route.checkpoints.map((checkpoint, index) => (
          <CircleMarker
            key={index}
            center={[checkpoint.lat, checkpoint.lon]}
            radius={selected ? dotSize : dotSize * 0.75}
            pathOptions={{
              color: "#fff",
              weight: 1.5,
              fillColor: RISKS[checkpoint.risk].color,
              fillOpacity: 1,
            }}
            eventHandlers={{ click: () => onSelectCheckpoint({ routeId: route.id, index }) }}
          />
        ))}
      </FeatureGroup>
      <Marker position={labelAt} icon={label} title={`Route ${route.id}`} eventHandlers={selectRoute} />
    </>
  );
});
