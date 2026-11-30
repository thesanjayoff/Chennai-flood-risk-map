"use client";

import { useParams } from "next/navigation";
import { useState } from "react";
import Link from "next/link";
import { WardCard } from "@/components/WardCard";
import { useFetchJson } from "@/lib/useFetchJson";
import { useI18n } from "@/lib/i18n";
import { generateWardCardImage } from "@/lib/shareCardImage";
import { useAppConfig } from "@/lib/providers";
import type { GeoJSONFeatureCollection, WardProperties } from "@/lib/types";

export default function WardDetailPage() {
  const params = useParams<{ id: string }>();
  const { t, locale } = useI18n();
  const appConfig = useAppConfig();
  const { data, loading, error } = useFetchJson<GeoJSONFeatureCollection<WardProperties>>("/data/wards.geojson");
  const [sharing, setSharing] = useState(false);

  const ward = data?.features.find((f) => f.properties.ward_id === params.id)?.properties;

  const handleShare = async () => {
    if (!ward) return;
    setSharing(true);
    try {
      const blob = await generateWardCardImage(ward, {
        locale,
        appName: appConfig.appName,
        labels: {
          rankBand: t("wardCard.scoreBand"),
          confidence: t("wardCard.confidence"),
          population: t("wardCard.population"),
          topReasons: t("wardCard.topReasons"),
          disclaimer: t("disclaimer.banner", { appName: appConfig.appName }),
        },
      });
      if (!blob) return;
      const file = new File([blob], `${ward.ward_id}.png`, { type: "image/png" });
      if (navigator.share && navigator.canShare?.({ files: [file] })) {
        await navigator.share({ files: [file], title: ward.ward_name_en });
      } else {
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `${ward.ward_id}.png`;
        a.click();
        URL.revokeObjectURL(url);
      }
    } finally {
      setSharing(false);
    }
  };

  if (loading) return <div className="p-6 text-sm text-slate-500">{t("common.loading")}</div>;
  if (error || !ward) return <div className="p-6 text-sm text-red-600">{t("common.error")}</div>;

  return (
    <div className="mx-auto max-w-2xl px-4 py-6">
      <Link href="/" className="text-sm font-medium text-[var(--brand)] underline underline-offset-2">
        ← {t("nav.map")}
      </Link>
      <div className="mt-3">
        <WardCard ward={ward} />
        <button
          type="button"
          onClick={handleShare}
          disabled={sharing}
          className="mt-3 rounded-md bg-[var(--brand)] px-4 py-2 text-sm font-medium text-white disabled:opacity-60"
        >
          {t("wardCard.shareImage")}
        </button>
      </div>
    </div>
  );
}
