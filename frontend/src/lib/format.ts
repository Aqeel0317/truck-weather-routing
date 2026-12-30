import type { Weather } from "../types";

export function formatDuration(minutes: number): string {
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  return hours ? `${hours} h ${rest} min` : `${rest} min`;
}

export function formatMiles(miles: number): string {
  return Math.round(miles).toLocaleString("en-US");
}

/** Local time at a place, such as "Thu 2:15 PM CST". */
export function formatTime(time: string | Date, timeZone: string): string {
  return new Intl.DateTimeFormat("en-US", {
    timeZone,
    weekday: "short",
    hour: "numeric",
    minute: "2-digit",
    timeZoneName: "short",
  })
    .format(new Date(time))
    .replace(",", "");
}

export function formatDateTime(time: string | Date, timeZone: string): string {
  return new Intl.DateTimeFormat("en-US", {
    timeZone,
    weekday: "short",
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
    timeZoneName: "short",
  }).format(new Date(time));
}

/** Wind always, rain and snow only when there is any. */
export function formatWeather({ wind_mph, rain_in_hr, snow_in_hr }: Weather): string {
  const parts = [`Wind ${Math.round(wind_mph)} mph`];
  if (rain_in_hr > 0) parts.push(`rain ${rain_in_hr.toFixed(2)} in/hr`);
  if (snow_in_hr > 0) parts.push(`snow ${snow_in_hr.toFixed(2)} in/hr`);
  return parts.join(", ");
}
