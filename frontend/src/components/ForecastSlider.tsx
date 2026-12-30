import Box from "@mui/material/Box";
import IconButton from "@mui/material/IconButton";
import Paper from "@mui/material/Paper";
import Slider from "@mui/material/Slider";
import SvgIcon from "@mui/material/SvgIcon";
import Typography from "@mui/material/Typography";
import { useEffect, useState } from "react";
import { formatDateTime } from "../lib/format";
import { RISKS } from "../lib/risk";
import { HOUR_ANIMATION_MS } from "../map/heatLayer";
import { RiskBadge } from "./RiskBadge";

const LAST_HOUR = 48;
const MARKS = [0, 12, 24, 36, 48].map((value) => ({ value, label: `${value} h` }));
const PLAY_ICON = "M8 5v14l11-7z";
const PAUSE_ICON = "M6 5h4v14H6zm8 0h4v14h-4z";

interface Props {
  departure: string;
  timezone: string;
  hour: number;
  onChange: (hour: number) => void;
}

export function ForecastSlider({ departure, timezone, hour, onChange }: Props) {
  const [playing, setPlaying] = useState(false);
  const isPlaying = playing && hour < LAST_HOUR;
  const time = new Date(new Date(departure).getTime() + hour * 3_600_000);

  useEffect(() => {
    if (!isPlaying) return;
    const timer = setTimeout(() => onChange(hour + 1), HOUR_ANIMATION_MS);
    return () => clearTimeout(timer);
  }, [isPlaying, hour, onChange]);

  function togglePlay() {
    if (!isPlaying && hour === LAST_HOUR) onChange(0);
    setPlaying(!isPlaying);
  }

  return (
    <Paper
      elevation={4}
      sx={{
        // Floats over the map on a wide screen. On a phone it sits below, to keep the map clear.
        position: { md: "absolute" },
        zIndex: 1000,
        bottom: 28,
        left: 16,
        right: 16,
        maxWidth: { md: 660 },
        mx: { md: "auto" },
        px: 2,
        pt: 1.5,
        pb: 1,
        borderRadius: { xs: 0, md: 1 },
      }}
    >
      <Box sx={{ display: "flex", alignItems: "center", gap: 1.5 }}>
        <IconButton
          aria-label={isPlaying ? "Pause" : "Play the next 48 hours"}
          onClick={togglePlay}
          sx={{
            width: 52,
            height: 52,
            color: "#fff",
            bgcolor: "primary.main",
            "&:hover": { bgcolor: "primary.dark" },
          }}
        >
          <SvgIcon fontSize="large">
            <path d={isPlaying ? PAUSE_ICON : PLAY_ICON} />
          </SvgIcon>
        </IconButton>
        <div>
          <Typography id="forecast-label" variant="body2" sx={{ color: "text.secondary" }}>
            Weather {hour === 0 ? "at departure" : `${hour} h after departure`}
          </Typography>
          <Typography variant="h3" component="p">
            {formatDateTime(time, timezone)}
          </Typography>
        </div>
      </Box>
      <Box sx={{ px: 2 }}>
        <Slider
          aria-labelledby="forecast-label"
          getAriaValueText={(value) => `${value} hours after departure`}
          min={0}
          max={LAST_HOUR}
          marks={MARKS}
          value={hour}
          onChange={(_, value) => {
            setPlaying(false);
            onChange(value as number);
          }}
        />
      </Box>
      <Box sx={{ display: "flex", flexWrap: "wrap", columnGap: 2, mt: 0.5 }}>
        {RISKS.map((risk) => (
          <RiskBadge key={risk.level} level={risk.level} />
        ))}
      </Box>
      <Typography variant="body2" sx={{ color: "text.secondary" }}>
        Band: weather at this time. Truck: where you are then. Dots: risk when you get there.
      </Typography>
    </Paper>
  );
}
