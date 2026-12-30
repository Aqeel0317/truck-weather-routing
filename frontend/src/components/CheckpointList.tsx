import Box from "@mui/material/Box";
import List from "@mui/material/List";
import ListItem from "@mui/material/ListItem";
import ListItemButton from "@mui/material/ListItemButton";
import ListItemText from "@mui/material/ListItemText";
import Typography from "@mui/material/Typography";
import { formatMiles, formatTime, formatWeather } from "../lib/format";
import type { Route } from "../types";
import { RiskBadge } from "./RiskBadge";

interface Props {
  route: Route;
  openIndex: number | null;
  onOpen: (index: number) => void;
}

export function CheckpointList({ route, openIndex, onOpen }: Props) {
  return (
    <section>
      <Typography variant="h3" component="h2">
        Checkpoints on Route {route.id}
      </Typography>
      <List dense>
        {route.checkpoints.map((checkpoint, index) => (
          <ListItem key={index} disablePadding divider>
            <ListItemButton
              selected={index === openIndex}
              onClick={() => onOpen(index)}
              sx={{ px: 1, gap: 1, minHeight: 60 }}
            >
              <Typography sx={{ width: 64, fontWeight: 600 }}>
                {formatMiles(checkpoint.mile)} mi
              </Typography>
              <ListItemText
                primary={formatTime(checkpoint.eta, checkpoint.timezone)}
                secondary={formatWeather(checkpoint)}
              />
              <Box sx={{ fontWeight: 600 }}>
                <RiskBadge level={checkpoint.risk} />
              </Box>
            </ListItemButton>
          </ListItem>
        ))}
      </List>
    </section>
  );
}
