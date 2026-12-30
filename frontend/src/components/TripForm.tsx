import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import TextField from "@mui/material/TextField";
import ToggleButton from "@mui/material/ToggleButton";
import ToggleButtonGroup from "@mui/material/ToggleButtonGroup";
import Typography from "@mui/material/Typography";
import { useState } from "react";
import { EXAMPLE_DESTINATIONS, EXAMPLE_ORIGINS } from "../lib/examples";
import type { Interval, Place, TripRequest } from "../types";
import { PlaceInput } from "./PlaceInput";

const INTERVALS: Interval[] = [10, 25, 50];

interface Props {
  busy: boolean;
  errors: Record<string, string>;
  onSubmit: (trip: TripRequest) => void;
}

export function TripForm({ busy, errors, onSubmit }: Props) {
  const [origin, setOrigin] = useState<Place>({ name: "" });
  const [destination, setDestination] = useState<Place>({ name: "" });
  const [departure, setDeparture] = useState(tomorrowMorning);
  const [load, setLoad] = useState("35000");
  const [interval, setInterval] = useState<Interval>(25);

  function submit(event: React.FormEvent) {
    event.preventDefault();
    onSubmit({ origin, destination, departure, load: Number(load), interval });
  }

  return (
    <Box component="form" onSubmit={submit} sx={{ display: "grid", gap: 2 }}>
      <PlaceInput
        label="Origin"
        placeholder="City or address"
        examples={EXAMPLE_ORIGINS}
        value={origin}
        error={errors.origin}
        onChange={setOrigin}
      />
      <PlaceInput
        label="Destination"
        placeholder="City or address"
        examples={EXAMPLE_DESTINATIONS}
        value={destination}
        error={errors.destination}
        onChange={setDestination}
      />
      <TextField
        label="Departure"
        type="datetime-local"
        required
        value={departure}
        onChange={(event) => setDeparture(event.target.value)}
        error={Boolean(errors.departure)}
        helperText={errors.departure ?? "Local time at the origin"}
        slotProps={{ inputLabel: { shrink: true } }}
      />
      <TextField
        label="Load weight (lb)"
        type="number"
        required
        value={load}
        onChange={(event) => setLoad(event.target.value)}
        error={Boolean(errors.load)}
        helperText={errors.load}
        slotProps={{ htmlInput: { min: 0, max: 200_000, step: "any", inputMode: "numeric" } }}
      />
      <div>
        <Typography id="interval-label" sx={{ mb: 0.5 }}>
          Check the weather every
        </Typography>
        <ToggleButtonGroup
          exclusive
          fullWidth
          color="primary"
          value={interval}
          aria-labelledby="interval-label"
          onChange={(_, miles: Interval | null) => miles && setInterval(miles)}
        >
          {INTERVALS.map((miles) => (
            <ToggleButton key={miles} value={miles}>
              {miles} miles
            </ToggleButton>
          ))}
        </ToggleButtonGroup>
      </div>
      <Button type="submit" variant="contained" size="large" loading={busy}>
        Plan routes
      </Button>
    </Box>
  );
}

/** Tomorrow at 08:00, in the format a datetime-local input expects. */
function tomorrowMorning(): string {
  const date = new Date();
  date.setDate(date.getDate() + 1);
  const pad = (value: number) => String(value).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T08:00`;
}
