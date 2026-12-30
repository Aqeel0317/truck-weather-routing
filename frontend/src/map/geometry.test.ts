import { expect, test } from "vitest";
import { heatColor, RISKS } from "../lib/risk";
import type { Checkpoint, LatLon, Route } from "../types";
import { pointAlong, splitLine } from "./geometry";
import { truckPosition } from "./truck";

test("splits a line into equal pieces that join up", () => {
  const line: LatLon[] = [[0, 0], [1, 0], [4, 0]];
  const pieces = splitLine(line, 4);

  expect(pieces).toHaveLength(4);
  expect(pieces.map((piece) => piece[0][0])).toEqual([0, 1, 2, 3]);
  expect(pieces.at(-1)?.at(-1)).toEqual([4, 0]);
  for (let i = 1; i < pieces.length; i++) expect(pieces[i][0]).toEqual(pieces[i - 1].at(-1));
});

test("keeps a line without length in one piece", () => {
  expect(splitLine([[1, 1], [1, 1]], 3)).toHaveLength(1);
});

test("heat colour matches the legend in the middle of each level", () => {
  for (const { level, color } of RISKS) {
    const [r, g, b] = heatColor(level + 0.5).match(/\d+/g)!.map(Number);
    const hex = [r, g, b].map((channel) => channel.toString(16).padStart(2, "0")).join("");
    expect(`#${hex}`).toBe(color);
  }
});

test("finds a point along a line", () => {
  const line: LatLon[] = [[0, 0], [1, 0], [4, 0]];
  expect(pointAlong(line, 0)).toEqual([0, 0]);
  expect(pointAlong(line, 0.5)).toEqual([2, 0]);
  expect(pointAlong(line, 1)).toEqual([4, 0]);
});

test("puts the truck where the ETAs say it is", () => {
  const checkpoint = (path_index: number, eta: string) => ({ path_index, eta }) as Checkpoint;
  const route = {
    geometry: [[0, 0], [1, 0], [2, 0]],
    checkpoints: [
      checkpoint(0, "2030-01-01T08:00:00Z"),
      checkpoint(1, "2030-01-01T09:00:00Z"),
      checkpoint(2, "2030-01-01T11:00:00Z"),
    ],
  } as Route;
  const at = (hours: number) => truckPosition(route, "2030-01-01T08:00:00Z", hours);

  expect(at(0)).toEqual([0, 0]);
  expect(at(0.5)).toEqual([0.5, 0]);
  expect(at(2)).toEqual([1.5, 0]);
  expect(at(40)).toEqual([2, 0]);
});
