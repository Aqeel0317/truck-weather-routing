import type { Place } from "../types";

/** Shown before the driver types anything. Any origin works with any destination. */
export const EXAMPLE_ORIGINS: Place[] = [
  { name: "Cheyenne, Wyoming", lat: 41.13998, lon: -104.82025 },
  { name: "Chicago, Illinois", lat: 41.85003, lon: -87.65005 },
  { name: "Dallas, Texas", lat: 32.78306, lon: -96.80667 },
  { name: "Minneapolis, Minnesota", lat: 44.97997, lon: -93.26384 },
  { name: "Seattle, Washington", lat: 47.60621, lon: -122.33207 },
];

export const EXAMPLE_DESTINATIONS: Place[] = [
  { name: "Billings, Montana", lat: 45.78329, lon: -108.50069 },
  { name: "Denver, Colorado", lat: 39.73915, lon: -104.9847 },
  { name: "Atlanta, Georgia", lat: 33.749, lon: -84.38798 },
  { name: "Kansas City, Missouri", lat: 39.09973, lon: -94.57857 },
  { name: "Salt Lake City, Utah", lat: 40.76078, lon: -111.89105 },
];
