export type RouteId = "A" | "B" | "C";
export type Interval = 10 | 25 | 50;
export type LatLon = [number, number];

/** 0 Low, 1 Moderate, 2 High, 3 Severe, 4 No Travel */
export type RiskLevel = 0 | 1 | 2 | 3 | 4;

/** Coordinates are missing when the driver typed a place without picking a suggestion. */
export interface Place {
  name: string;
  lat?: number;
  lon?: number;
}

export interface TripRequest {
  origin: Place;
  destination: Place;
  departure: string;
  load: number;
  interval: Interval;
}

export interface Weather {
  wind_mph: number;
  rain_in_hr: number;
  snow_in_hr: number;
}

/** One value per hour, from departure (index 0) to 48 hours later. */
export interface HourlyForecast {
  wind_mph: number[];
  rain_in_hr: number[];
  snow_in_hr: number[];
  /** Risk as a continuous number. The whole part is the risk level. */
  heat: number[];
}

export interface Checkpoint extends Weather {
  mile: number;
  lat: number;
  lon: number;
  /** Position of this checkpoint in the route's geometry. */
  path_index: number;
  eta: string;
  timezone: string;
  risk: RiskLevel;
  hourly: HourlyForecast;
}

export interface Route {
  id: RouteId;
  roads: string;
  distance_miles: number;
  duration_minutes: number;
  arrival: string;
  no_travel_miles: number;
  severe_miles: number;
  high_miles: number;
  average_risk: number;
  geometry: LatLon[];
  checkpoints: Checkpoint[];
}

export interface TripPlan {
  origin: Required<Place>;
  destination: Required<Place>;
  departure: string;
  timezone: string;
  load_lb: number;
  interval_miles: Interval;
  recommended_route_id: RouteId;
  reason: string;
  safe_to_travel: boolean;
  routes: Route[];
}

export interface CheckpointRef {
  routeId: RouteId;
  index: number;
}
