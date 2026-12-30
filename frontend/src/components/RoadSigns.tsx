import Box from "@mui/material/Box";
import { SIGN } from "../theme";

/** Road numbers drawn like the signs a driver looks for. Named roads stay plain text. */
export function RoadSigns({ roads }: { roads: string }) {
  if (!roads) return <span>Local roads</span>;
  return (
    <Box component="span" sx={{ display: "inline-flex", flexWrap: "wrap", gap: 0.75 }}>
      {roads.split(", ").map((road) => (
        <RoadSign key={road} road={road} />
      ))}
    </Box>
  );
}

function RoadSign({ road }: { road: string }) {
  const isNumbered = /^[A-Z]{1,2} \d+/.test(road);
  if (!isNumbered) return <span>{road}</span>;

  const isInterstate = road.startsWith("I ");
  return (
    <Box
      component="span"
      sx={{
        px: 0.875,
        pt: "3px",
        borderRadius: "5px",
        border: "2px solid",
        borderColor: isInterstate ? "#fff" : "#1b2430",
        borderTopColor: isInterstate ? "#c8202f" : undefined,
        borderTopWidth: isInterstate ? 5 : 2,
        bgcolor: isInterstate ? SIGN.blue : "#fff",
        color: isInterstate ? "#fff" : "#1b2430",
        fontSize: "1rem",
        fontWeight: 700,
        lineHeight: 1.2,
        whiteSpace: "nowrap",
      }}
    >
      {isInterstate ? road.replace("I ", "I-") : road}
    </Box>
  );
}
