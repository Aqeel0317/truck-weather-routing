import type { RiskLevel, RouteId } from "../types";

export const RISKS: { level: RiskLevel; label: string; color: string }[] = [
  { level: 0, label: "Low", color: "#4fb286" },
  { level: 1, label: "Moderate", color: "#f2c230" },
  { level: 2, label: "High", color: "#f07b28" },
  { level: 3, label: "Severe", color: "#d42f35" },
  { level: 4, label: "No Travel", color: "#5d1049" },
];

export const ROUTE_COLORS: Record<RouteId, string> = {
  A: "#1d5fd1",
  B: "#8a3fd1",
  C: "#00798a",
};

// Each level's own colour sits in the middle of its range, and the map blends in between.
const COLOR_STOPS = [
  { at: 0, rgb: toRgb("#b4dfcb") },
  ...RISKS.map((risk) => ({ at: risk.level + 0.5, rgb: toRgb(risk.color) })),
];

export function heatColor(heat: number): string {
  const next = COLOR_STOPS.findIndex((stop) => stop.at >= heat);
  if (next === 0) return toCss(COLOR_STOPS[0].rgb);
  if (next === -1) return toCss(COLOR_STOPS[COLOR_STOPS.length - 1].rgb);

  const from = COLOR_STOPS[next - 1];
  const to = COLOR_STOPS[next];
  const share = (heat - from.at) / (to.at - from.at);
  return toCss(from.rgb.map((channel, i) => channel + (to.rgb[i] - channel) * share));
}

function toRgb(hex: string): number[] {
  return [1, 3, 5].map((start) => parseInt(hex.slice(start, start + 2), 16));
}

function toCss(rgb: number[]): string {
  return `rgb(${rgb.map(Math.round).join(",")})`;
}
