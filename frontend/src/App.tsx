import Box from "@mui/material/Box";
import Collapse from "@mui/material/Collapse";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useState } from "react";
import { CheckpointList } from "./components/CheckpointList";
import { Recommendation } from "./components/Recommendation";
import { RouteCard } from "./components/RouteCard";
import { ErrorMessage, LoadingMessage, SampleNotice } from "./components/StatusMessages";
import { TripForm } from "./components/TripForm";
import { TripSummary } from "./components/TripSummary";
import { TripMap } from "./map/TripMap";
import type { CheckpointRef, RouteId, TripPlan } from "./types";
import { useTripPlan } from "./useTripPlan";

const ROUTES_WANTED = 3;

export default function App() {
  const trip = useTripPlan();
  const [editing, setEditing] = useState(true);
  const [selectedRouteId, setSelectedRouteId] = useState<RouteId | null>(null);
  const [checkpoint, setCheckpoint] = useState<CheckpointRef | null>(null);

  const { state } = trip;
  const plan = state.status === "ready" ? state.plan : null;
  const selectedRoute = plan?.routes.find((route) => route.id === selectedRouteId);

  async function show(loading: Promise<TripPlan | null>) {
    setCheckpoint(null);
    const loaded = await loading;
    if (!loaded) return;
    setSelectedRouteId(loaded.recommended_route_id);
    setEditing(false);
    window.scrollTo({ top: 0 });
  }

  function selectRoute(id: RouteId) {
    setSelectedRouteId(id);
    setCheckpoint(null);
  }

  function selectCheckpoint(next: CheckpointRef | null) {
    setCheckpoint(next);
    if (next) setSelectedRouteId(next.routeId);
  }

  return (
    <Box
      sx={{
        display: "grid",
        gridTemplateColumns: { xs: "minmax(0, 1fr)", md: "440px 1fr" },
        height: { md: "100dvh" },
      }}
    >
      {/* On a phone the panel dissolves, so the map can sit between the answer and the details. */}
      <Box
        component="main"
        sx={{
          display: { xs: "contents", md: "block" },
          overflowY: "auto",
          borderRight: 1,
          borderColor: "divider",
        }}
      >
        <Stack spacing={2.5} sx={{ p: { xs: 2, md: 3 }, pb: { md: 0 } }}>
          <Typography variant="h1">Truck Weather Routing</Typography>

          {plan && !editing && <TripSummary plan={plan} onChange={() => setEditing(true)} />}
          <Collapse in={editing} sx={editing ? undefined : { mt: "0 !important" }}>
            {/* Room for the floating label of the first field, which Collapse would cut off. */}
            <Box sx={{ pt: 1 }}>
              <TripForm
                busy={state.status === "loading"}
                errors={state.status === "failed" ? state.error.fields : {}}
                onSubmit={(request) => show(trip.plan(request))}
              />
            </Box>
          </Collapse>

          {state.status === "loading" && <LoadingMessage />}
          {state.status === "failed" && (
            <ErrorMessage error={state.error} onOpenSample={() => show(trip.openSample())} />
          )}
          {state.status === "ready" && state.isSample && <SampleNotice plan={state.plan} />}
          {plan && <Recommendation plan={plan} />}
        </Stack>

        {plan && (
          <Stack spacing={2.5} sx={{ p: { xs: 2, md: 3 }, order: { xs: 1, md: 0 } }}>
            <Stack component="section" spacing={1.25} aria-label="Route options">
              {plan.routes.map((route) => (
                <RouteCard
                  key={route.id}
                  route={route}
                  recommended={route.id === plan.recommended_route_id}
                  selected={route.id === selectedRouteId}
                  onSelect={() => selectRoute(route.id)}
                />
              ))}
              {plan.routes.length < ROUTES_WANTED && (
                <Typography sx={{ color: "text.secondary" }}>
                  No other route was different enough without being much slower.
                </Typography>
              )}
            </Stack>

            {selectedRoute && (
              <CheckpointList
                route={selectedRoute}
                openIndex={checkpoint?.index ?? null}
                onOpen={(index) => selectCheckpoint({ routeId: selectedRoute.id, index })}
              />
            )}
          </Stack>
        )}
      </Box>

      <TripMap
        plan={plan}
        selectedRouteId={selectedRouteId}
        checkpoint={checkpoint}
        onSelectRoute={selectRoute}
        onSelectCheckpoint={selectCheckpoint}
      />
    </Box>
  );
}
