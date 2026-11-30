"use client";

import { useI18n } from "@/lib/i18n";
import { useFetchJson } from "@/lib/useFetchJson";

interface SourceEntry {
  id: string;
  name: string;
  source_url: string;
  licence: string;
  status: string;
  notes: string;
}

interface MethodologyFull {
  sources: { layers: SourceEntry[] };
}

const FILES = [
  { path: "/data/cells.geojson", key: "downloads.geojson", extra: "cells.geojson" },
  { path: "/data/wards.geojson", key: "downloads.geojson", extra: "wards.geojson" },
  { path: "/data/flood_events.geojson", key: "downloads.geojson", extra: "flood_events.geojson" },
  { path: "/data/citizen_reports.geojson", key: "downloads.geojson", extra: "citizen_reports.geojson" },
  { path: "/data/neer_nokku.gpkg", key: "downloads.geopackage", extra: "neer_nokku.gpkg" },
  { path: "/data/methodology.json", key: "downloads.methodology", extra: "" },
  { path: "/data/evaluation.json", key: "downloads.evaluation", extra: "" },
];

export default function DownloadsPage() {
  const { t } = useI18n();
  const { data: methodology } = useFetchJson<MethodologyFull>("/data/methodology.json");

  return (
    <div className="mx-auto max-w-3xl space-y-6 px-4 py-6">
      <div>
        <h1 className="text-lg font-semibold text-slate-900">{t("downloads.title")}</h1>
        <p className="mt-1 text-sm text-slate-600">{t("downloads.subtitle")}</p>
      </div>

      <div className="rounded-lg border border-black/10 bg-white p-4">
        <ul className="divide-y divide-black/5">
          {FILES.map((f) => (
            <li key={f.path} className="flex items-center justify-between py-2 text-sm">
              <span>
                {t(f.key)} {f.extra && <code className="ml-1 text-xs text-slate-500">{f.extra}</code>}
              </span>
              <a href={f.path} download className="font-medium text-[var(--brand)] underline underline-offset-2">
                ⬇
              </a>
            </li>
          ))}
        </ul>
        <p className="mt-3 text-xs text-slate-500">{t("downloads.apiNote")}</p>
      </div>

      <div className="rounded-lg border border-black/10 bg-white p-4">
        <h2 className="font-semibold text-slate-900">{t("downloads.sources")}</h2>
        <div className="mt-2 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="text-slate-500">
                <th className="py-1 pr-2">{t("downloads.title").split(" ")[0]}</th>
                <th className="py-1 pr-2">{t("common.source")}</th>
                <th className="py-1 pr-2">{t("common.licence")}</th>
                <th className="py-1">Status</th>
              </tr>
            </thead>
            <tbody>
              {methodology?.sources?.layers.map((layer) => (
                <tr key={layer.id} className="border-t border-black/5">
                  <td className="py-1.5 pr-2 font-medium">{layer.name}</td>
                  <td className="py-1.5 pr-2">
                    <a href={layer.source_url} target="_blank" rel="noopener noreferrer" className="text-[var(--brand)] underline">
                      link
                    </a>
                  </td>
                  <td className="py-1.5 pr-2">{layer.licence}</td>
                  <td className="py-1.5">
                    <span
                      className={`rounded px-1.5 py-0.5 ${
                        layer.status === "demo_synthetic" ? "bg-amber-100 text-amber-800" : "bg-emerald-100 text-emerald-800"
                      }`}
                    >
                      {layer.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
