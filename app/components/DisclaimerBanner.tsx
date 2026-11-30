"use client";

import { useState } from "react";
import Link from "next/link";
import { useI18n } from "@/lib/i18n";

export function DisclaimerBanner({ appName }: { appName: string }) {
  const { t } = useI18n();
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="border-b border-amber-300 bg-amber-50 px-4 py-2 text-sm text-amber-900">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-2">
        <span aria-hidden="true">⚠️</span>
        <p className="flex-1">{t("disclaimer.banner", { appName })}</p>
        <button
          type="button"
          className="shrink-0 font-semibold underline underline-offset-2"
          onClick={() => setExpanded((v) => !v)}
        >
          {t("disclaimer.readMore")}
        </button>
      </div>
      {expanded && (
        <div className="mx-auto mt-2 max-w-6xl text-amber-900/90">
          <Link href="/method" className="underline underline-offset-2">
            {t("method.title")}
          </Link>
        </div>
      )}
    </div>
  );
}
