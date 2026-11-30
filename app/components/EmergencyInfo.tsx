"use client";

import { useI18n } from "@/lib/i18n";

// Verified against public reporting as of the date below. Numbers and
// portals can and do change -- always prefer the official sites over this
// cached list if you can reach them.
const LAST_CHECKED = "2026-11-30";

const CONTACTS = [
  { number: "112", label_en: "National emergency number (all services)", label_ta: "தேசிய அவசர எண் (அனைத்து சேவைகளும்)" },
  { number: "100", label_en: "Police", label_ta: "காவல்துறை" },
  { number: "101", label_en: "Fire & rescue", label_ta: "தீயணைப்பு & மீட்பு" },
  { number: "108", label_en: "Ambulance / medical emergency", label_ta: "ஆம்புலன்ஸ் / மருத்துவ அவசரநிலை" },
  { number: "1913", label_en: "Greater Chennai Corporation helpline (waterlogging, rain-related complaints, rescue requests)", label_ta: "பெருநகர சென்னை மாநகராட்சி உதவி எண் (நீர்த்தேக்கம், மழை தொடர்பான புகார்கள், மீட்பு கோரிக்கைகள்)" },
];

const PORTALS = [
  { url: "https://www.chennaicorporation.gov.in", label_en: "Greater Chennai Corporation", label_ta: "பெருநகர சென்னை மாநகராட்சி" },
  { url: "https://www.tnsdma.tn.gov.in", label_en: "Tamil Nadu State Disaster Management Authority", label_ta: "தமிழ்நாடு மாநில பேரிடர் மேலாண்மை ஆணையம்" },
  { url: "https://mausam.imd.gov.in", label_en: "India Meteorological Department (IMD) forecasts & warnings", label_ta: "இந்திய வானிலை ஆய்வு மையம் (IMD) முன்னறிவிப்புகள் & எச்சரிக்கைகள்" },
];

export function EmergencyInfo() {
  const { t, locale } = useI18n();
  return (
    <div id="emergency" className="rounded-lg border border-red-200 bg-red-50 p-4">
      <h2 className="font-semibold text-red-900">{t("emergency.title")}</h2>
      <p className="mt-1 text-sm font-medium text-red-900">{t("emergency.callToAction")}</p>
      <ul className="mt-3 space-y-1.5 text-sm text-red-900">
        {CONTACTS.map((c) => (
          <li key={c.number} className="flex items-baseline gap-2">
            <a href={`tel:${c.number}`} className="font-mono text-base font-bold underline">
              {c.number}
            </a>
            <span>{locale === "ta" ? c.label_ta : c.label_en}</span>
          </li>
        ))}
      </ul>
      <h3 className="mt-3 text-xs font-semibold text-red-900">{locale === "ta" ? "அதிகாரப்பூர்வ இணையதளங்கள்" : "Official portals"}</h3>
      <ul className="mt-1 space-y-1 text-sm">
        {PORTALS.map((p) => (
          <li key={p.url}>
            <a href={p.url} target="_blank" rel="noopener noreferrer" className="text-[var(--brand)] underline underline-offset-2">
              {locale === "ta" ? p.label_ta : p.label_en}
            </a>
          </li>
        ))}
      </ul>
      <p className="mt-3 text-xs text-red-800">
        {t("emergency.note")} {t("common.lastUpdated")}: {LAST_CHECKED}.
      </p>
    </div>
  );
}
