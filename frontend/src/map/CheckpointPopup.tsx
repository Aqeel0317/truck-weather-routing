import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { useMemo } from "react";
import { Popup } from "react-leaflet";
import { RiskBadge } from "../components/RiskBadge";
import { formatTime, formatWeather } from "../lib/format";
import type { Checkpoint, LatLon, RiskLevel, RouteId, Weather } from "../types";

interface Props {
  routeId: RouteId;
  checkpoint: Checkpoint;
  hour: number;
  onClose: () => void;
}

export function CheckpointPopup({ routeId, checkpoint, hour, onClose }: Props) {
  const { lat, lon, hourly } = checkpoint;
  // react-leaflet reopens the popup whenever it gets a new position array.
  const position = useMemo((): LatLon => [lat, lon], [lat, lon]);
  const forecast: Weather = {
    wind_mph: hourly.wind_mph[hour],
    rain_in_hr: hourly.rain_in_hr[hour],
    snow_in_hr: hourly.snow_in_hr[hour],
  };

  return (
    <Popup
      position={position}
      minWidth={230}
      eventHandlers={{ remove: onClose }}
    >
      <Typography component="strong" variant="h3" sx={{ display: "block" }}>
        Route {routeId}, mile {Math.round(checkpoint.mile)}
      </Typography>
      <Reading
        title={`On arrival, ${formatTime(checkpoint.eta, checkpoint.timezone)}`}
        weather={checkpoint}
        risk={checkpoint.risk}
      />
      <Reading
        title={hour ? `At the slider time, +${hour} h` : "At the slider time, departure"}
        weather={forecast}
        risk={Math.floor(hourly.heat[hour]) as RiskLevel}
      />
    </Popup>
  );
}

interface ReadingProps {
  title: string;
  weather: Weather;
  risk: RiskLevel;
}

function Reading({ title, weather, risk }: ReadingProps) {
  return (
    <Box sx={{ mt: 1, fontSize: "0.9375rem" }}>
      <Box sx={{ color: "text.secondary" }}>{title}</Box>
      <strong>
        <RiskBadge level={risk} />
      </strong>
      <div>{formatWeather(weather)}</div>
    </Box>
  );
}
