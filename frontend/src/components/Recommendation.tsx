import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { SIGN } from "../theme";
import type { TripPlan } from "../types";
import { RoadSigns } from "./RoadSigns";

const HEAVY_LOAD_LB = 30_000;

/** The answer to "which way do I go?", drawn as a highway sign. */
export function Recommendation({ plan }: { plan: TripPlan }) {
  const best = plan.routes.find((route) => route.id === plan.recommended_route_id);
  const isHeavy = plan.load_lb > HEAVY_LOAD_LB;

  return (
    <Box
      component="section"
      role="status"
      sx={{
        p: 0.5,
        borderRadius: 1.5,
        bgcolor: plan.safe_to_travel ? SIGN.green : SIGN.red,
        color: "#fff",
      }}
    >
      <Box sx={{ px: 2, pt: 1.75, pb: 1.25, border: "2px solid #fff", borderRadius: 1.25 }}>
        {plan.safe_to_travel ? (
          <>
            <Typography variant="h1" component="h2">
              Take Route {plan.recommended_route_id}
            </Typography>
            <Box sx={{ my: 1 }}>{best && <RoadSigns roads={best.roads} />}</Box>
            <Typography>{plan.reason}</Typography>
          </>
        ) : (
          <>
            <Typography variant="h1" component="h2">
              Do not leave at this time
            </Typography>
            <Typography sx={{ mt: 0.75 }}>
              Every route crosses No Travel weather. Route {plan.recommended_route_id} is the least
              bad. Try a later departure{isHeavy && " or a lighter load"}.
            </Typography>
          </>
        )}
      </Box>
    </Box>
  );
}
