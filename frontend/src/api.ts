import type { Place, TripPlan, TripRequest } from "./types";

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  /** Messages for single form fields, by field name. */
  readonly fields: Record<string, string>;

  constructor(message: string, fields: Record<string, string> = {}) {
    super(message);
    this.fields = fields;
  }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}/api${path}`, options);
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError("The planning server cannot be reached. Check your connection and try again.");
  }

  const body = await response.json().catch(() => null);
  if (!response.ok || body === null) {
    throw new ApiError(body?.detail ?? "Something went wrong on the server. Please try again.", body?.fields);
  }
  return body;
}

export function planTrip(trip: TripRequest): Promise<TripPlan> {
  return request("/routes/plan/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(trip),
  });
}

export function searchPlaces(text: string, signal: AbortSignal): Promise<Place[]> {
  return request(`/places/?q=${encodeURIComponent(text)}`, { signal });
}

/** A real plan saved earlier, offered when the live services are down. */
export async function loadSamplePlan(): Promise<TripPlan> {
  const response = await fetch("/sample-plan.json");
  if (!response.ok) throw new ApiError("The sample trip could not be loaded.");
  return response.json();
}
