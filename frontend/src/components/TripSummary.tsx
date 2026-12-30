import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Typography from "@mui/material/Typography";
import { formatDateTime } from "../lib/format";
import type { TripPlan } from "../types";

interface Props {
  plan: TripPlan;
  onChange: () => void;
}

/** Takes the place of the form once there is a plan, to leave room for the answer. */
export function TripSummary({ plan, onChange }: Props) {
  return (
    <Box sx={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 1.5 }}>
      <div>
        <Typography sx={{ fontWeight: 700 }}>
          {plan.origin.name} to {plan.destination.name}
        </Typography>
        <Typography variant="body2" sx={{ color: "text.secondary" }}>
          {formatDateTime(plan.departure, plan.timezone)}, {plan.load_lb.toLocaleString("en-US")} lb
        </Typography>
      </div>
      <Button variant="outlined" onClick={onChange} sx={{ flex: "none", minHeight: 48 }}>
        Change
      </Button>
    </Box>
  );
}
