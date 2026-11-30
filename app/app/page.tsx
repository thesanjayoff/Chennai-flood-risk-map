"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useState } from "react";
import { LayerPanel } from "@/components/LayerPanel";
import { Legend } from "@/components/Legend";
import { useI18n } from "@/lib/i18n";
import { useFetchJson } from "@/lib/useFetchJson";
import type { LayerVisibility } from "@/components/MapView";

const MapView = dynamic(() => import("@/components/MapView").then((m) => m.MapView), {
  ssr: false,
  loading: () => (
    <div className="flex h-full items-center justify-center text-slate-500">Loading map…</div>
  ),
});

interface MethodologyLite {
  events: Array<{ id: string; label_en: string; label_ta: string }>;
  app?: { repoDataVersion?: string };
}

export default function HomePage() {
  const { t } = useI18n();
  const { data: methodology } = useFetchJson<MethodologyLite>("/data/methodology.json");

  const [layers, setLayers] = useState<LayerVisibility>({
    susceptibility: true,
    wards: true,
    floodEvents: false,
    citizenReports: false,
    osmWater: false,
    equity: false,
  });
  const [selectedEventId, setSelectedEventId] = useState("all");

  return (
    <div className="flex h-[calc(100vh-7.5rem)] flex-col">
      <div className="border-b border-black/10 bg-white px-4 py-3">
        <h1 className="text-lg font-semibold text-slate-900">{t("home.title")}</h1>
        <p className="mt-0.5 max-w-3xl text-sm text-slate-600">{t("home.subtitle")}</p>
        <div className="mt-1 flex flex-wrap gap-3 text-xs">
          <Link href="/compare" className="font-medium text-[var(--brand)] underline underline-offset-2">
            {t("home.exploreWards")}
          </Link>
          <Link href="/method#emergency" className="font-medium text-red-700 underline underline-offset-2">
            {t("home.emergencyLinkText")}
          </Link>
        </div>
      </div>

      <div className="relative flex-1">
        <MapView layers={layers} selectedEventId={selectedEventId} />
        <div className="pointer-events-none absolute inset-0 flex justify-between gap-3 p-3">
          <div className="pointer-events-auto flex max-w-[15rem] flex-col gap-3">
            <LayerPanel
              layers={layers}
              onChange={setLayers}
              events={methodology?.events ?? []}
              selectedEventId={selectedEventId}
              onEventChange={setSelectedEventId}
            />
          </div>
          <div className="pointer-events-auto flex max-w-[15rem] flex-col gap-3">
            <Legend dataVintage={methodology?.app?.repoDataVersion} />
          </div>
        </div>
      </div>
    </div>
  );
}
