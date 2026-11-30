"use client";

import { useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { WardCard } from "@/components/WardCard";
import { useFetchJson } from "@/lib/useFetchJson";
import { useI18n } from "@/lib/i18n";
import type { GeoJSONFeatureCollection, WardProperties } from "@/lib/types";

export default function ComparePage() {
  return (
    <Suspense fallback={null}>
      <ComparePageInner />
    </Suspense>
  );
}

function ComparePageInner() {
  const { t, locale } = useI18n();
  const searchParams = useSearchParams();
  const { data, loading } = useFetchJson<GeoJSONFeatureCollection<WardProperties>>("/data/wards.geojson");
  const wards = data?.features.map((f) => f.properties) ?? [];

  const [idA, setIdA] = useState<string>(() => searchParams.get("a") ?? "");
  const [idB, setIdB] = useState<string>("");

  const wardA = wards.find((w) => w.ward_id === idA);
  const wardB = wards.find((w) => w.ward_id === idB);

  return (
    <div className="mx-auto max-w-4xl px-4 py-6">
      <h1 className="text-lg font-semibold text-slate-900">{t("compare.title")}</h1>

      <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-600">{t("compare.pickFirst")}</label>
          <select
            value={idA}
            onChange={(e) => setIdA(e.target.value)}
            className="w-full rounded border border-black/10 px-2 py-1.5 text-sm"
          >
            <option value="">—</option>
            {wards.map((w) => (
              <option key={w.ward_id} value={w.ward_id}>
                {locale === "ta" ? w.ward_name_ta : w.ward_name_en}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-600">{t("compare.pickSecond")}</label>
          <select
            value={idB}
            onChange={(e) => setIdB(e.target.value)}
            className="w-full rounded border border-black/10 px-2 py-1.5 text-sm"
          >
            <option value="">—</option>
            {wards.map((w) => (
              <option key={w.ward_id} value={w.ward_id}>
                {locale === "ta" ? w.ward_name_ta : w.ward_name_en}
              </option>
            ))}
          </select>
        </div>
      </div>

      {loading && <p className="mt-4 text-sm text-slate-500">{t("common.loading")}</p>}

      {!wardA && !wardB && !loading && <p className="mt-6 text-sm text-slate-500">{t("compare.noSelection")}</p>}

      <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2">
        {wardA && <WardCard ward={wardA} />}
        {wardB && <WardCard ward={wardB} />}
      </div>

      {!idA && !idB && wards.length > 0 && (
        <div className="mt-8">
          <h2 className="mb-2 text-sm font-semibold text-slate-700">{t("home.exploreWards")}</h2>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            {wards.map((w) => (
              <WardCard key={w.ward_id} ward={w} compact />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
