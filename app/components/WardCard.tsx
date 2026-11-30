"use client";

import Link from "next/link";
import { useI18n } from "@/lib/i18n";
import type { WardProperties } from "@/lib/types";
import { RANK_COLORS } from "@/lib/types";

function rankFromScore(score: number): number {
  if (score < 0.2) return 0;
  if (score < 0.4) return 1;
  if (score < 0.6) return 2;
  if (score < 0.8) return 3;
  return 4;
}

function confidenceFromUncertainty(meanUnc: number): number {
  // coarse, local-only bands for display when the ward wasn't pre-classified
  if (meanUnc < 0.05) return 2;
  if (meanUnc < 0.12) return 1;
  return 0;
}

export function WardCard({ ward, compact = false }: { ward: WardProperties; compact?: boolean }) {
  const { t, locale } = useI18n();

  if (ward.n_cells === 0) {
    return (
      <div className="rounded-lg border border-black/10 bg-white p-4 text-sm text-slate-500">
        {locale === "ta" ? ward.ward_name_ta : ward.ward_name_en}: {ward.warning}
      </div>
    );
  }

  const score = ward.susceptibility_area_weighted ?? 0;
  const rank = rankFromScore(score);
  const conf = confidenceFromUncertainty(ward.uncertainty_mean ?? 0);
  const dist = ward.within_ward_distribution;

  return (
    <div className="rounded-lg border border-black/10 bg-white p-4 shadow-sm">
      <div className="flex items-start justify-between gap-2">
        <div>
          <h3 className="font-semibold text-slate-900">{locale === "ta" ? ward.ward_name_ta : ward.ward_name_en}</h3>
          <p className="text-xs text-slate-500">{locale === "ta" ? ward.zone_name_ta : ward.zone_name_en}</p>
        </div>
        <span
          className="shrink-0 rounded-full px-2.5 py-1 text-xs font-semibold text-slate-900"
          style={{ backgroundColor: RANK_COLORS[rank] }}
        >
          {t(`rankBands.${rank}`)}
        </span>
      </div>

      <dl className="mt-3 grid grid-cols-2 gap-2 text-sm">
        <div>
          <dt className="text-xs text-slate-500">{t("wardCard.confidence")}</dt>
          <dd>{t(`confidence.${conf}`)}</dd>
        </div>
        <div>
          <dt className="text-xs text-slate-500">{t("wardCard.population")}</dt>
          <dd>{ward.estimated_population?.toLocaleString() ?? "—"}</dd>
        </div>
        <div>
          <dt className="text-xs text-slate-500">{t("wardCard.area")}</dt>
          <dd>{ward.area_km2?.toFixed(2)} km²</dd>
        </div>
        <div>
          <dt className="text-xs text-slate-500">{t("compare.title")}</dt>
          <dd>{(score * 100).toFixed(0)}/100</dd>
        </div>
      </dl>

      {!compact && (
        <>
          {dist && (
            <div className="mt-3">
              <h4 className="text-xs font-semibold text-slate-700">{t("wardCard.withinWard")}</h4>
              <p className="text-xs text-slate-500">{t("wardCard.withinWardNote")}</p>
              <div className="mt-1 flex h-2 overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full bg-[var(--brand)]"
                  style={{ width: `${Math.max(2, dist.max * 100)}%` }}
                  title={`min ${dist.min.toFixed(2)} / median ${dist.median.toFixed(2)} / max ${dist.max.toFixed(2)}`}
                />
              </div>
              <p className="mt-1 text-xs text-slate-500">
                {(dist.min * 100).toFixed(0)} – {(dist.median * 100).toFixed(0)} – {(dist.max * 100).toFixed(0)} / 100
                (min–median–max)
              </p>
            </div>
          )}

          {ward.top_reasons && ward.top_reasons.length > 0 && (
            <div className="mt-3">
              <h4 className="text-xs font-semibold text-slate-700">{t("wardCard.topReasons")}</h4>
              <ul className="mt-1 list-disc space-y-0.5 pl-4 text-sm text-slate-700">
                {ward.top_reasons.map((r) => (
                  <li key={r.feature}>{locale === "ta" ? r.text_ta : r.text_en}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="mt-3 rounded-md bg-slate-50 p-2 text-xs text-slate-600">
            <strong>{t("wardCard.unknown")}:</strong> {t("wardCard.unknownText")}
          </div>

          {ward.synthetic_demo && (
            <p className="mt-2 text-xs italic text-amber-700">{t("wardCard.synthetic")}</p>
          )}

          <div className="mt-3 flex flex-wrap gap-3 text-xs">
            <Link href="/method" className="font-medium text-[var(--brand)] underline underline-offset-2">
              {t("wardCard.methodLink")}
            </Link>
            <Link href={`/compare?a=${ward.ward_id}`} className="font-medium text-[var(--brand)] underline underline-offset-2">
              {t("wardCard.compareWith")}
            </Link>
          </div>
        </>
      )}
    </div>
  );
}
