"use client";

import { EmergencyInfo } from "@/components/EmergencyInfo";
import { useFetchJson } from "@/lib/useFetchJson";
import { useI18n } from "@/lib/i18n";
import type { GeoJSONFeatureCollection, WardProperties } from "@/lib/types";

interface OpenMeteoResponse {
  current?: { precipitation: number; rain: number; time: string };
  hourly?: { time: string[]; precipitation: number[]; precipitation_probability: number[] };
  attribution: string;
  error?: string;
}

const ELEVATED_RAIN_MM = 2; // mm in the current hour -- a modest, documented threshold, not a forecast claim

export default function RainPage() {
  const { t, locale } = useI18n();
  const { data: rain, loading, error } = useFetchJson<OpenMeteoResponse>("/api/rain");
  const { data: wards } = useFetchJson<GeoJSONFeatureCollection<WardProperties>>("/data/wards.geojson");

  const currentPrecip = rain?.current?.precipitation ?? 0;
  const isElevated = currentPrecip >= ELEVATED_RAIN_MM;

  const topWards = (wards?.features ?? [])
    .map((f) => f.properties)
    .filter((w) => w.n_cells > 0)
    .sort((a, b) => (b.susceptibility_area_weighted ?? 0) - (a.susceptibility_area_weighted ?? 0))
    .slice(0, 3);

  return (
    <div className="mx-auto max-w-2xl space-y-4 px-4 py-6">
      <div>
        <h1 className="text-lg font-semibold text-slate-900">{t("rain.title")}</h1>
        <p className="mt-1 text-sm text-slate-600">{t("rain.subtitle")}</p>
      </div>

      {loading && <p className="text-sm text-slate-500">{t("rain.loading")}</p>}
      {(error || rain?.error) && <p className="text-sm text-red-600">{t("rain.error")}</p>}

      {rain?.current && (
        <div className="rounded-lg border border-black/10 bg-white p-4">
          <p className="text-3xl font-bold text-[var(--brand)]">{currentPrecip.toFixed(1)} mm</p>
          <p className="text-sm text-slate-500">
            {locale === "ta" ? "இப்போதைய மழைப்பொழிவு" : "Current precipitation"} ({rain.current.time})
          </p>

          {rain.hourly && (
            <div className="mt-3 flex items-end gap-1" aria-hidden="true">
              {rain.hourly.precipitation.slice(0, 12).map((mm, i) => (
                <div
                  key={i}
                  className="w-full rounded-t bg-[var(--brand)]/70"
                  style={{ height: `${Math.min(80, 8 + mm * 20)}px` }}
                  title={`${rain.hourly!.time[i]}: ${mm.toFixed(1)} mm`}
                />
              ))}
            </div>
          )}
          <p className="mt-1 text-xs text-slate-500">{t("rain.attribution")}</p>
        </div>
      )}

      {isElevated && topWards.length > 0 && (
        <div className="rounded-lg border border-orange-200 bg-orange-50 p-4">
          <h2 className="font-semibold text-orange-900">{t("rain.payAttention")}</h2>
          <p className="mt-1 text-sm text-orange-900">{t("rain.payAttentionNote")}</p>
          <ul className="mt-2 list-disc space-y-0.5 pl-4 text-sm text-orange-900">
            {topWards.map((w) => (
              <li key={w.ward_id}>{locale === "ta" ? w.ward_name_ta : w.ward_name_en}</li>
            ))}
          </ul>
        </div>
      )}

      <p className="text-sm font-medium text-slate-700">{t("rain.neverStateWillFlood")}</p>

      <EmergencyInfo />
    </div>
  );
}
