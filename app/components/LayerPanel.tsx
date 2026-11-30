"use client";

import { useI18n } from "@/lib/i18n";
import type { LayerVisibility } from "@/components/MapView";

interface EventOption {
  id: string;
  label_en: string;
  label_ta: string;
}

export function LayerPanel({
  layers,
  onChange,
  events,
  selectedEventId,
  onEventChange,
}: {
  layers: LayerVisibility;
  onChange: (next: LayerVisibility) => void;
  events: EventOption[];
  selectedEventId: string;
  onEventChange: (id: string) => void;
}) {
  const { t, locale } = useI18n();

  const toggle = (key: keyof LayerVisibility) => {
    if (key === "equity") {
      onChange({ ...layers, equity: !layers.equity });
      return;
    }
    onChange({ ...layers, [key]: !layers[key] });
  };

  const rows: Array<{ key: keyof LayerVisibility; label: string }> = [
    { key: "susceptibility", label: t("layers.susceptibility") },
    { key: "wards", label: t("layers.wards") },
    { key: "floodEvents", label: t("layers.floodEvents") },
    { key: "citizenReports", label: t("layers.citizenReports") },
    { key: "osmWater", label: t("layers.osmWater") },
  ];

  return (
    <div className="space-y-3 rounded-lg border border-black/10 bg-white/95 p-3 text-sm shadow-sm backdrop-blur">
      <h2 className="font-semibold text-slate-800">{t("home.layers")}</h2>
      <ul className="space-y-1.5">
        {rows.map((row) => (
          <li key={row.key}>
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={layers[row.key]}
                onChange={() => toggle(row.key)}
                className="h-4 w-4 accent-[var(--brand)]"
              />
              {row.label}
            </label>
          </li>
        ))}
      </ul>

      {(layers.floodEvents || layers.citizenReports) && events.length > 0 && (
        <div>
          <label className="mb-1 block text-xs font-medium text-slate-500">{t("compare.title")}</label>
          <select
            value={selectedEventId}
            onChange={(e) => onEventChange(e.target.value)}
            className="w-full rounded border border-black/10 px-2 py-1 text-sm"
          >
            <option value="all">{t("common.allEvents")}</option>
            {events.map((ev) => (
              <option key={ev.id} value={ev.id}>
                {locale === "ta" ? ev.label_ta : ev.label_en}
              </option>
            ))}
          </select>
        </div>
      )}

      <div className="border-t border-black/10 pt-2">
        <label className="flex items-center gap-2">
          <input
            type="checkbox"
            checked={layers.equity}
            onChange={() => toggle("equity")}
            className="h-4 w-4 accent-[var(--brand)]"
          />
          {layers.equity ? t("home.equityHide") : t("home.equityToggle")}
        </label>
      </div>
    </div>
  );
}
