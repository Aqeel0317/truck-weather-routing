import type { LatLon, Route } from "../types";
import { pointAlong } from "./geometry";

/** Where the truck is on a route, a number of hours after departure. */
export function truckPosition(route: Route, departure: string, hours: number): LatLon {
  const time = new Date(departure).getTime() + hours * 3_600_000;
  const { checkpoints, geometry } = route;

  const next = checkpoints.findIndex((checkpoint) => new Date(checkpoint.eta).getTime() > time);
  if (next === -1) return geometry[geometry.length - 1]; // already there
  if (next === 0) return geometry[0];

  const from = checkpoints[next - 1];
  const to = checkpoints[next];
  const leftAt = new Date(from.eta).getTime();
  const share = (time - leftAt) / (new Date(to.eta).getTime() - leftAt);
  return pointAlong(geometry.slice(from.path_index, to.path_index + 1), share);
}
