"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import {
  Map as MLMap,
  NavigationControl,
  Popup,
  setWorkerUrl,
  type FilterSpecification,
  type GeoJSONSource,
  type MapMouseEvent,
} from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { osmRasterStyle } from "@/lib/mapStyle";
import { useFetchJson } from "@/lib/useFetchJson";
import { useI18n } from "@/lib/i18n";
import type {
  CellProperties,
  CitizenReportProperties,
  FloodEventProperties,
  GeoJSONFeatureCollection,
  WardProperties,
} from "@/lib/types";
import { RANK_COLORS } from "@/lib/types";

interface MethodologyLite {
  aoi_bounds_wgs84?: { min_lon: number; min_lat: number; max_lon: number; max_lat: number };
  events: Array<{ id: string; label_en: string; label_ta: string }>;
}

export interface LayerVisibility {
  susceptibility: boolean;
  wards: boolean;
  floodEvents: boolean;
  citizenReports: boolean;
  osmWater: boolean;
  equity: boolean;
}

const DEFAULT_BOUNDS = { min_lon: 80.205, min_lat: 12.985, max_lon: 80.25, max_lat: 13.02 };

const VERIFICATION_COLORS: Record<string, string> = {
  unverified: "#9ca3af",
  community_confirmed: "#60a5fa",
  verified: "#2563eb",
};

export function MapView({
  layers,
  selectedEventId,
}: {
  layers: LayerVisibility;
  selectedEventId: string | "all";
}) {
  const router = useRouter();
  const { locale, t } = useI18n();
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<MLMap | null>(null);
  const popupRef = useRef<Popup | null>(null);
  const [ready, setReady] = useState(false);

  const { data: methodology } = useFetchJson<MethodologyLite>("/data/methodology.json");
  const { data: cells } = useFetchJson<GeoJSONFeatureCollection<CellProperties>>("/data/cells.geojson");
  const { data: wards } = useFetchJson<GeoJSONFeatureCollection<WardProperties>>("/data/wards.geojson");
  const { data: floodEvents } = useFetchJson<GeoJSONFeatureCollection<FloodEventProperties>>("/data/flood_events.geojson");
  const { data: reports } = useFetchJson<GeoJSONFeatureCollection<CitizenReportProperties>>("/data/citizen_reports.geojson");
  const { data: osmWater } = useFetchJson<GeoJSONFeatureCollection<Record<string, unknown>>>("/data/osm_water.geojson");

  const bounds = methodology?.aoi_bounds_wgs84 ?? DEFAULT_BOUNDS;

  // --- init map once ---
  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    // Turbopack can't statically resolve maplibre-gl's runtime Blob-based
    // worker loader, which otherwise fails silently with "Worker failed to
    // load" and leaves every GeoJSON-driven layer invisible (the raster
    // basemap still renders since it needs no worker). Point it at the
    // pre-built worker bundle copied into public/ instead.
    setWorkerUrl("/maplibre-gl-worker.mjs");
    const map = new MLMap({
      container: containerRef.current,
      style: osmRasterStyle,
      center: [(bounds.min_lon + bounds.max_lon) / 2, (bounds.min_lat + bounds.max_lat) / 2],
      zoom: 13.3,
      attributionControl: { compact: true },
    });
    map.addControl(new NavigationControl({ showCompass: false }), "top-right");
    map.on("load", () => setReady(true));
    mapRef.current = map;
    return () => {
      map.remove();
      mapRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // --- cells layer (susceptibility / equity) ---
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready || !cells) return;

    if (!map.getSource("cells")) {
      map.addSource("cells", { type: "geojson", data: cells as unknown as GeoJSON.FeatureCollection });
      map.addLayer({
        id: "cells-fill",
        type: "fill",
        source: "cells",
        paint: {
          "fill-color": [
            "match",
            ["get", "rank_band"],
            0, RANK_COLORS[0],
            1, RANK_COLORS[1],
            2, RANK_COLORS[2],
            3, RANK_COLORS[3],
            4, RANK_COLORS[4],
            "#cccccc",
          ],
          "fill-opacity": 0.6,
        },
      });
      map.addLayer({
        id: "cells-equity",
        type: "fill",
        source: "cells",
        paint: {
          "fill-color": [
            "interpolate",
            ["linear"],
            ["get", "population_density_per_km2"],
            4000, "#fde9d9",
            30000, "#7a2e2e",
          ],
          "fill-opacity": 0.65,
        },
        layout: { visibility: "none" },
      });
    } else {
      (map.getSource("cells") as GeoJSONSource).setData(cells as unknown as GeoJSON.FeatureCollection);
    }

    map.setLayoutProperty("cells-fill", "visibility", layers.susceptibility && !layers.equity ? "visible" : "none");
    map.setLayoutProperty("cells-equity", "visibility", layers.equity ? "visible" : "none");
  }, [cells, ready, layers.susceptibility, layers.equity]);

  // --- wards layer ---
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready || !wards) return;

    if (!map.getSource("wards")) {
      map.addSource("wards", { type: "geojson", data: wards as unknown as GeoJSON.FeatureCollection });
      map.addLayer({
        id: "wards-line",
        type: "line",
        source: "wards",
        paint: { "line-color": "#1f2937", "line-width": 1.5, "line-dasharray": [2, 1] },
      });
      map.addLayer({
        id: "wards-hit",
        type: "fill",
        source: "wards",
        paint: { "fill-opacity": 0 },
      });
      map.on("click", "wards-hit", (e) => {
        const wardId = e.features?.[0]?.properties?.ward_id as string | undefined;
        if (wardId) router.push(`/ward/${wardId}`);
      });
      map.on("mouseenter", "wards-hit", () => (map.getCanvas().style.cursor = "pointer"));
      map.on("mouseleave", "wards-hit", () => (map.getCanvas().style.cursor = ""));
    } else {
      (map.getSource("wards") as GeoJSONSource).setData(wards as unknown as GeoJSON.FeatureCollection);
    }
    map.setLayoutProperty("wards-line", "visibility", layers.wards ? "visible" : "none");
  }, [wards, ready, layers.wards, router]);

  // --- flood events layer ---
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready || !floodEvents) return;

    if (!map.getSource("flood_events")) {
      map.addSource("flood_events", { type: "geojson", data: floodEvents as unknown as GeoJSON.FeatureCollection });
      map.addLayer({
        id: "flood-events-fill",
        type: "fill",
        source: "flood_events",
        paint: { "fill-color": "#6d28d9", "fill-opacity": 0.35 },
      });
    } else {
      (map.getSource("flood_events") as GeoJSONSource).setData(floodEvents as unknown as GeoJSON.FeatureCollection);
    }
    const filter: FilterSpecification | null =
      selectedEventId === "all" ? null : ["==", ["get", "event_id"], selectedEventId];
    map.setFilter("flood-events-fill", filter);
    map.setLayoutProperty("flood-events-fill", "visibility", layers.floodEvents ? "visible" : "none");
  }, [floodEvents, ready, layers.floodEvents, selectedEventId]);

  // --- citizen reports layer ---
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready || !reports) return;

    if (!map.getSource("reports")) {
      map.addSource("reports", { type: "geojson", data: reports as unknown as GeoJSON.FeatureCollection });
      map.addLayer({
        id: "reports-circle",
        type: "circle",
        source: "reports",
        paint: {
          "circle-radius": 6,
          "circle-color": [
            "match",
            ["get", "verification_status"],
            "verified", VERIFICATION_COLORS.verified,
            "community_confirmed", VERIFICATION_COLORS.community_confirmed,
            VERIFICATION_COLORS.unverified,
          ],
          "circle-stroke-width": 1.5,
          "circle-stroke-color": "#ffffff",
        },
      });
    } else {
      (map.getSource("reports") as GeoJSONSource).setData(reports as unknown as GeoJSON.FeatureCollection);
    }
    const filter: FilterSpecification | null =
      selectedEventId === "all" ? null : ["==", ["get", "event_id"], selectedEventId];
    map.setFilter("reports-circle", filter);
    map.setLayoutProperty("reports-circle", "visibility", layers.citizenReports ? "visible" : "none");
  }, [reports, ready, layers.citizenReports, selectedEventId]);

  // --- optional real OSM water layer ---
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready || !osmWater) return;

    if (!map.getSource("osm_water")) {
      map.addSource("osm_water", { type: "geojson", data: osmWater as unknown as GeoJSON.FeatureCollection });
      map.addLayer({
        id: "osm-water-line",
        type: "line",
        source: "osm_water",
        paint: { "line-color": "#2563eb", "line-width": 2 },
      });
    } else {
      (map.getSource("osm_water") as GeoJSONSource).setData(osmWater as unknown as GeoJSON.FeatureCollection);
    }
    map.setLayoutProperty("osm-water-line", "visibility", layers.osmWater ? "visible" : "none");
  }, [osmWater, ready, layers.osmWater]);

  // --- cell click popup ---
  const handleCellClick = useCallback(
    (e: MapMouseEvent) => {
      const map = mapRef.current;
      if (!map) return;
      const feats = map.queryRenderedFeatures(e.point, { layers: ["cells-fill", "cells-equity"] });
      if (!feats.length) return;
      const props = feats[0].properties as CellProperties;

      popupRef.current?.remove();
      const bandLabel = locale === "ta" ? props.rank_band_ta : props.rank_band_en;
      const confLabel = locale === "ta" ? props.confidence_band_ta : props.confidence_band_en;
      const html = `
        <div style="font-size:13px;line-height:1.4;min-width:200px">
          <strong>${bandLabel}</strong> &middot; ${confLabel}<br/>
          ${t("wardCard.scoreBand")}: ${(props.susceptibility_score * 100).toFixed(0)}/100<br/>
          HAND: ${props.hand_m.toFixed(1)} m &middot; TWI: ${props.twi.toFixed(1)}<br/>
          ${t("home.dataVintage")}: ${t("wardCard.synthetic")}
        </div>`;
      popupRef.current = new Popup({ closeButton: true })
        .setLngLat(e.lngLat)
        .setHTML(html)
        .addTo(map);
    },
    [locale, t],
  );

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready) return;
    map.on("click", handleCellClick);
    return () => {
      map.off("click", handleCellClick);
    };
  }, [ready, handleCellClick]);

  return <div ref={containerRef} className="h-full w-full" role="application" aria-label={t("home.title")} />;
}
