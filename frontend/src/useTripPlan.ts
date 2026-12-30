import { useState } from "react";
import { ApiError, loadSamplePlan, planTrip } from "./api";
import type { TripPlan, TripRequest } from "./types";

type State =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "failed"; error: ApiError }
  | { status: "ready"; plan: TripPlan; isSample: boolean };

export function useTripPlan() {
  const [state, setState] = useState<State>({ status: "idle" });

  async function run(load: () => Promise<TripPlan>, isSample: boolean) {
    setState({ status: "loading" });
    try {
      const plan = await load();
      setState({ status: "ready", plan, isSample });
      return plan;
    } catch (cause) {
      const error = cause instanceof ApiError ? cause : new ApiError("Something went wrong.");
      setState({ status: "failed", error });
      return null;
    }
  }

  return {
    state,
    plan: (trip: TripRequest) => run(() => planTrip(trip), false),
    openSample: () => run(loadSamplePlan, true),
  };
}
