"use client";

import { useI18n } from "@/lib/i18n";
import { CHECKLISTS, CHECKLIST_SOURCE_NOTE_EN, CHECKLIST_SOURCE_NOTE_TA } from "@/lib/checklistContent";

export default function PreparePage() {
  const { t, locale } = useI18n();

  return (
    <div className="mx-auto max-w-2xl space-y-5 px-4 py-6">
      <div>
        <h1 className="text-lg font-semibold text-slate-900">{t("prepare.title")}</h1>
        <p className="mt-1 text-sm text-slate-600">{t("prepare.subtitle")}</p>
      </div>

      {CHECKLISTS.map((section) => (
        <div key={section.key} className="rounded-lg border border-black/10 bg-white p-4">
          <h2 className="font-semibold text-slate-900">{t(`prepare.${section.key}`)}</h2>
          <ul className="mt-2 list-disc space-y-1.5 pl-4 text-sm text-slate-700">
            {(locale === "ta" ? section.items_ta : section.items_en).map((item, i) => (
              <li key={i}>{item}</li>
            ))}
          </ul>
        </div>
      ))}

      <p className="text-xs text-slate-500">{locale === "ta" ? CHECKLIST_SOURCE_NOTE_TA : CHECKLIST_SOURCE_NOTE_EN}</p>
    </div>
  );
}
