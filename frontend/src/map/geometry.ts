import type { LatLon, Route } from "../types";

/** Cut a line into pieces of equal length. Neighbouring pieces share their end point. */
export function splitLine(line: LatLon[], pieces: number): LatLon[][] {
  const lengths = line.slice(1).map((point, i) => distance(line[i], point));
  const pieceLength = lengths.reduce((sum, length) => sum + length, 0) / pieces;
  if (!pieceLength) return [line];

  const result: LatLon[][] = [];
  let current: LatLon[] = [line[0]];
  let room = pieceLength;

  for (let i = 0; i < lengths.length; i++) {
    let start = line[i];
    const end = line[i + 1];
    let left = lengths[i];

    while (left > room && result.length < pieces - 1) {
      const share = room / left;
      const cut: LatLon = [
        start[0] + (end[0] - start[0]) * share,
        start[1] + (end[1] - start[1]) * share,
      ];
      result.push([...current, cut]);
      current = [cut];
      start = cut;
      left -= room;
      room = pieceLength;
    }
    current.push(end);
    room -= left;
  }
  result.push(current);
  return result;
}

/** The point at a share, from 0 to 1, of a line's length. */
export function pointAlong(line: LatLon[], share: number): LatLon {
  const lengths = line.slice(1).map((point, i) => distance(line[i], point));
  let left = share * lengths.reduce((sum, length) => sum + length, 0);

  for (let i = 0; i < lengths.length; i++) {
    if (left <= lengths[i] && lengths[i] > 0) {
      const part = left / lengths[i];
      const [from, to] = [line[i], line[i + 1]];
      return [from[0] + (to[0] - from[0]) * part, from[1] + (to[1] - from[1]) * part];
    }
    left -= lengths[i];
  }
  return line[line.length - 1];
}

/** The checkpoint of a route that is furthest from the other routes: a clear spot for a label. */
export function labelPosition(route: Route, routes: Route[]): LatLon {
  const others = routes.filter((other) => other !== route).flatMap((other) => other.checkpoints);
  const stops = route.checkpoints.map(({ lat, lon }): LatLon => [lat, lon]);
  const middle = stops[Math.floor(stops.length / 2)];
  if (!others.length) return middle;

  const clearance = (point: LatLon) =>
    Math.min(...others.map((other) => distance(point, [other.lat, other.lon])));
  return stops.reduce((best, stop) => (clearance(stop) > clearance(best) ? stop : best), middle);
}

function distance(a: LatLon, b: LatLon): number {
  const eastScale = Math.cos((a[0] * Math.PI) / 180);
  return Math.hypot(b[0] - a[0], (b[1] - a[1]) * eastScale);
}
