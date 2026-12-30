import L from "leaflet";
import { animate } from "../lib/animate";
import { heatColor } from "../lib/risk";
import type { Route } from "../types";
import { splitLine } from "./geometry";

/** Time to blend from one forecast hour to the next. */
export const HOUR_ANIMATION_MS = 280;

const PANE = "heat";
const BAND_WIDTH = 24;
const MIN_PIECE_MILES = 5;
const MAX_PIECES = 600;

interface Piece {
  line: L.Polyline;
  color: string;
  /** Hourly heat at the checkpoints before and after this piece. */
  from: number[];
  to: number[];
  /** Where the piece sits between the two, from 0 to 1. */
  position: number;
}

/**
 * The weather band along the routes.
 *
 * Each stretch between checkpoints is cut into short pieces on one canvas. Moving the slider
 * only changes the colour of those pieces, so nothing is fetched and React does not render.
 */
export class HeatLayer {
  private pieces: Piece[];
  private group: L.LayerGroup;
  private shownHour: number;
  private stopAnimation = () => {};

  constructor(map: L.Map, routes: Route[], hour: number) {
    if (!map.getPane(PANE)) {
      const pane = map.createPane(PANE);
      pane.style.zIndex = "350"; // above the map tiles, below the routes
      pane.style.opacity = "0.6"; // set once here, so overlapping pieces do not add up
      pane.style.pointerEvents = "none";
    }
    this.shownHour = hour;
    this.pieces = buildPieces(routes, L.canvas({ pane: PANE, padding: 0.3 }));
    this.paint();
    this.group = L.layerGroup(this.pieces.map((piece) => piece.line)).addTo(map);
  }

  /** Blend from the hour on screen to a new one. */
  showHour(hour: number) {
    this.stopAnimation();
    const start = this.shownHour;
    if (hour === start) return;

    this.stopAnimation = animate(HOUR_ANIMATION_MS, (progress) => {
      this.shownHour = start + (hour - start) * progress;
      this.paint();
    });
  }

  remove() {
    this.stopAnimation();
    this.group.remove();
  }

  private paint() {
    for (const piece of this.pieces) {
      const from = valueAt(piece.from, this.shownHour);
      const to = valueAt(piece.to, this.shownHour);
      const color = heatColor(from + (to - from) * piece.position);
      if (color !== piece.color) {
        piece.color = color;
        piece.line.setStyle({ color });
      }
    }
  }
}

function buildPieces(routes: Route[], renderer: L.Renderer): Piece[] {
  const totalMiles = routes.reduce((sum, route) => sum + route.distance_miles, 0);
  const pieceMiles = Math.max(MIN_PIECE_MILES, totalMiles / MAX_PIECES);

  return routes.flatMap((route) =>
    route.checkpoints.slice(1).flatMap((next, i) => {
      const previous = route.checkpoints[i];
      const section = route.geometry.slice(previous.path_index, next.path_index + 1);
      const count = Math.max(1, Math.round((next.mile - previous.mile) / pieceMiles));

      return splitLine(section, count).map((points, index) => ({
        line: L.polyline(points, { renderer, weight: BAND_WIDTH, opacity: 1, interactive: false }),
        color: "",
        from: previous.hourly.heat,
        to: next.hourly.heat,
        position: (index + 0.5) / count,
      }));
    }),
  );
}

function valueAt(hourly: number[], hour: number): number {
  const before = Math.floor(hour);
  const after = Math.min(before + 1, hourly.length - 1);
  return hourly[before] + (hourly[after] - hourly[before]) * (hour - before);
}
