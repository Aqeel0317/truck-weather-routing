import Box from "@mui/material/Box";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { useEffect, useMemo, useRef, useState } from "react";
import { MapContainer, TileLayer, useMap, useMapEvents } from "react-leaflet";
import { ForecastSlider } from "../components/ForecastSlider";
import type { CheckpointRef, RouteId, TripPlan } from "../types";
import { CheckpointPopup } from "./CheckpointPopup";
import { labelPosition } from "./geometry";
import { HeatCorridor } from "./HeatCorridor";
import "./map.css";
import { RouteLayer } from "./RouteLayer";
import { TruckMarker } from "./TruckMarker";

const USA: L.LatLngBoundsExpression = [
  [25, -124],
  [49, -67],
];
const SLIDER_ROOM = 220; // the forecast panel covers this much of the map on a wide screen
const WIDE_SCREEN = "(min-width: 900px)";
const METERS_PER_MILE = 1609.344;

interface Props {
  plan: TripPlan | null;
  selectedRouteId: RouteId | null;
  checkpoint: CheckpointRef | null;
  onSelectRoute: (id: RouteId) => void;
  onSelectCheckpoint: (checkpoint: CheckpointRef | null) => void;
}

export function TripMap(props: Props) {
  const { plan, checkpoint } = props;
  const frame = useRef<HTMLDivElement>(null);
  // The hour lives here, so moving the slider leaves the rest of the page alone.
  const [hour, setHour] = useState(0);
  const [shownPlan, setShownPlan] = useState(plan);
  if (plan !== shownPlan) {
    setShownPlan(plan);
    setHour(0);
  }

  // On a phone the checkpoint list is far below the map its popup opens on.
  useEffect(() => {
    if (checkpoint) frame.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [checkpoint]);

  // A canvas with some tolerance keeps hundreds of checkpoints fast and easy to tap.
  const renderer = useMemo(() => L.canvas({ tolerance: 8, padding: 0.3 }), []);

  return (
    <Box sx={{ position: "relative", height: { md: "100%" } }}>
      <Box ref={frame} sx={{ height: { xs: "56dvh", md: "100%" } }}>
        <MapContainer bounds={USA} renderer={renderer} zoomSnap={0.5}>
          <TileLayer
            url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            maxZoom={19}
          />
          {plan && <PlanLayers {...props} plan={plan} hour={hour} />}
        </MapContainer>
      </Box>
      {plan && (
        <ForecastSlider
          departure={plan.departure}
          timezone={plan.timezone}
          hour={hour}
          onChange={setHour}
        />
      )}
    </Box>
  );
}

function PlanLayers({
  plan,
  hour,
  selectedRouteId,
  checkpoint,
  onSelectRoute,
  onSelectCheckpoint,
}: Props & { plan: TripPlan; hour: number }) {
  const { routes } = plan;
  const dotSize = useDotSize(plan);
  const labels = useMemo(() => routes.map((route) => labelPosition(route, routes)), [routes]);

  const selectedRoute = routes.find((route) => route.id === selectedRouteId);
  const openRoute = checkpoint && routes.find((route) => route.id === checkpoint.routeId);
  const openCheckpoint = checkpoint && openRoute?.checkpoints[checkpoint.index];

  return (
    <>
      <FitToRoutes plan={plan} />
      <HeatCorridor routes={routes} hour={hour} />
      {routes.map((route, i) => (
        <RouteLayer
          key={route.id}
          route={route}
          labelAt={labels[i]}
          recommended={route.id === plan.recommended_route_id}
          selected={route.id === selectedRouteId}
          dotSize={dotSize}
          onSelectRoute={onSelectRoute}
          onSelectCheckpoint={onSelectCheckpoint}
        />
      ))}
      {selectedRoute && (
        <TruckMarker route={selectedRoute} departure={plan.departure} hour={hour} />
      )}
      {checkpoint && openCheckpoint && (
        <CheckpointPopup
          key={`${checkpoint.routeId}${checkpoint.index}`}
          routeId={checkpoint.routeId}
          checkpoint={openCheckpoint}
          hour={hour}
          onClose={() => onSelectCheckpoint(null)}
        />
      )}
    </>
  );
}

/** Smaller dots when the map is zoomed out, so neighbouring checkpoints stay apart. */
function useDotSize(plan: TripPlan): number {
  const map = useMap();
  const [zoom, setZoom] = useState(() => map.getZoom());
  useMapEvents({ zoomend: () => setZoom(map.getZoom()) });

  const latitude = (plan.origin.lat * Math.PI) / 180;
  const metersPerPixel = (40_075_017 * Math.cos(latitude)) / (256 * 2 ** zoom);
  const spacing = (plan.interval_miles * METERS_PER_MILE) / metersPerPixel;
  return Math.max(3.5, Math.min(spacing * 0.35, 8));
}

function FitToRoutes({ plan }: { plan: TripPlan }) {
  const map = useMap();
  useEffect(() => {
    const bounds = L.latLngBounds(plan.routes.flatMap((route) => route.geometry));
    const below = matchMedia(WIDE_SCREEN).matches ? SLIDER_ROOM : 30;
    map.fitBounds(bounds, { paddingTopLeft: [40, 50], paddingBottomRight: [40, below] });
  }, [map, plan]);
  return null;
}
