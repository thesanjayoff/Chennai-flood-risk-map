"use client";

import Link from "next/link";
import { useI18n } from "@/lib/i18n";
import { RANK_COLORS } from "@/lib/types";

export function Legend({ dataVintage }: { dataVintage?: string }) {
  const { t } = useI18n();
  return (
    <div className="space-y-2 rounded-lg border border-black/10 bg-white/95 p-3 text-sm shadow-sm backdrop-blur">
      <h2 className="font-semibold text-slate-800">{t("home.legendTitle")}</h2>
      <ul className="space-y-1">
        {RANK_COLORS.map((color, i) => (
          <li key={i} className="flex items-center gap-2">
            <span className="inline-block h-3 w-5 rounded-sm" style={{ backgroundColor: color }} />
            <span>{t(`rankBands.${i}`)}</span>
          </li>
        ))}
      </ul>
      <p className="text-xs text-slate-500">{t("confidence.about")}</p>
      {dataVintage && (
        <p className="text-xs text-slate-500">
          {t("home.dataVintage")}: {dataVintage}
        </p>
      )}
      <Link href="/method" className="text-xs font-medium text-[var(--brand)] underline underline-offset-2">
        {t("wardCard.methodLink")}
      </Link>
    </div>
  );
}
