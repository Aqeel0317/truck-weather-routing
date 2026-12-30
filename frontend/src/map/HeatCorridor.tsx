import { useEffect, useRef } from "react";
import { useMap } from "react-leaflet";
import type { Route } from "../types";
import { HeatLayer } from "./heatLayer";

interface Props {
  routes: Route[];
  hour: number;
}

export function HeatCorridor({ routes, hour }: Props) {
  const map = useMap();
  const layer = useRef<HeatLayer>(null);

  useEffect(() => {
    const heat = new HeatLayer(map, routes, 0);
    layer.current = heat;
    return () => heat.remove();
  }, [map, routes]);

  useEffect(() => layer.current?.showHour(hour), [routes, hour]);

  return null;
}
