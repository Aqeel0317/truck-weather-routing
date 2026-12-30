import Box from "@mui/material/Box";
import { RISKS } from "../lib/risk";
import type { RiskLevel } from "../types";

export function RiskBadge({ level }: { level: RiskLevel }) {
  const { label, color } = RISKS[level];
  return (
    <Box
      component="span"
      sx={{ display: "inline-flex", alignItems: "center", gap: 0.75, whiteSpace: "nowrap" }}
    >
      <Box
        component="span"
        sx={{ width: 12, height: 12, mt: "-3px", borderRadius: "50%", bgcolor: color }}
      />
      {label}
    </Box>
  );
}
