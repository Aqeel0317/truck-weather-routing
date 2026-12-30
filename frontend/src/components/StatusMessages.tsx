import Alert from "@mui/material/Alert";
import AlertTitle from "@mui/material/AlertTitle";
import Button from "@mui/material/Button";
import Skeleton from "@mui/material/Skeleton";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useEffect, useState } from "react";
import type { ApiError } from "../api";
import { formatDateTime } from "../lib/format";
import type { TripPlan } from "../types";

const SLOW_AFTER_MS = 12_000;

export function LoadingMessage() {
  const [slow, setSlow] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => setSlow(true), SLOW_AFTER_MS);
    return () => clearTimeout(timer);
  }, []);

  return (
    <Stack spacing={1.25}>
      <Typography sx={{ color: "text.secondary" }}>
        {slow
          ? "Still working. The free server can need a minute to wake up."
          : "Finding routes and checking the weather at every checkpoint…"}
      </Typography>
      {[1, 2, 3].map((card) => (
        <Skeleton key={card} variant="rounded" height={140} />
      ))}
    </Stack>
  );
}

interface ErrorProps {
  error: ApiError;
  onOpenSample: () => void;
}

export function ErrorMessage({ error, onOpenSample }: ErrorProps) {
  const isFormError = Object.keys(error.fields).length > 0;
  if (isFormError) return null; // shown next to the field instead

  return (
    <Alert severity="error">
      {error.message}
      <Button size="small" onClick={onOpenSample} sx={{ display: "block", mt: 1, px: 0 }}>
        Open a saved sample trip
      </Button>
    </Alert>
  );
}

export function SampleNotice({ plan }: { plan: TripPlan }) {
  return (
    <Alert severity="warning">
      <AlertTitle>Sample data, not a live forecast</AlertTitle>
      This trip was saved earlier, for a departure on{" "}
      {formatDateTime(plan.departure, plan.timezone)} with {plan.load_lb.toLocaleString("en-US")}{" "}
      lb.
    </Alert>
  );
}
