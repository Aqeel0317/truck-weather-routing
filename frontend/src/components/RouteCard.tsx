import Avatar from "@mui/material/Avatar";
import Box from "@mui/material/Box";
import Card from "@mui/material/Card";
import CardActionArea from "@mui/material/CardActionArea";
import Chip from "@mui/material/Chip";
import Typography from "@mui/material/Typography";
import { formatDuration, formatMiles, formatTime } from "../lib/format";
import { RISKS, ROUTE_COLORS } from "../lib/risk";
import type { Route } from "../types";
import { RoadSigns } from "./RoadSigns";

interface Props {
  route: Route;
  recommended: boolean;
  selected: boolean;
  onSelect: () => void;
}

export function RouteCard({ route, recommended, selected, onSelect }: Props) {
  const destination = route.checkpoints[route.checkpoints.length - 1];

  return (
    <Card
      variant="outlined"
      sx={selected ? { borderColor: "text.primary", boxShadow: "inset 0 0 0 1px" } : undefined}
    >
      <CardActionArea aria-pressed={selected} onClick={onSelect} sx={{ p: 1.75, font: "inherit" }}>
        <Box sx={{ display: "flex", alignItems: "center", gap: 1.25 }}>
          <Avatar
            variant="rounded"
            sx={{
              width: 36,
              height: 36,
              pt: "3px",
              bgcolor: ROUTE_COLORS[route.id],
              fontSize: "1.25rem",
              fontWeight: 800,
            }}
          >
            {route.id}
          </Avatar>
          <Typography component="strong" variant="h2" sx={{ flex: 1 }}>
            {formatDuration(route.duration_minutes)}
          </Typography>
          {recommended && (
            <Chip label="Recommended" color="success" sx={{ fontWeight: 700, fontSize: "0.9375rem", pt: "2px" }} />
          )}
        </Box>

        <Box sx={{ mt: 1.25 }}>
          <RoadSigns roads={route.roads} />
        </Box>
        <Typography sx={{ my: 0.75, color: "text.secondary" }}>
          {formatMiles(route.distance_miles)} mi, arrives{" "}
          {formatTime(route.arrival, destination.timezone)}
        </Typography>

        <RiskStrip route={route} />

        <Box sx={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr) 1.3fr", mt: 1.25 }}>
          <Figure label="No Travel" value={`${formatMiles(route.no_travel_miles)} mi`} />
          <Figure label="Severe" value={`${formatMiles(route.severe_miles)} mi`} />
          <Figure label="High" value={`${formatMiles(route.high_miles)} mi`} />
          <Figure label="Average risk" value={`${route.average_risk.toFixed(2)} of 4`} />
        </Box>
      </CardActionArea>
    </Card>
  );
}

function Figure({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <Typography variant="body2" sx={{ color: "text.secondary" }}>
        {label}
      </Typography>
      <Typography sx={{ fontWeight: 600 }}>{value}</Typography>
    </div>
  );
}

/** The trip from start to finish, coloured by the risk on arrival at each checkpoint. */
function RiskStrip({ route }: { route: Route }) {
  const { checkpoints, distance_miles } = route;

  const stops = checkpoints.map((checkpoint, i) => {
    const before = checkpoints[i - 1]?.mile ?? checkpoint.mile;
    const after = checkpoints[i + 1]?.mile ?? checkpoint.mile;
    const [start, end] = [before, after].map(
      (mile) => ((mile + checkpoint.mile) / 2 / distance_miles) * 100,
    );
    return `${RISKS[checkpoint.risk].color} ${start}% ${end}%`;
  });

  return (
    <Box
      aria-hidden="true"
      sx={{ height: 12, borderRadius: 1 }}
      style={{ background: `linear-gradient(to right, ${stops.join(", ")})` }}
    />
  );
}
