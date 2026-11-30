"use client";

import { useState } from "react";
import { useI18n } from "@/lib/i18n";
import type { DepthCategory } from "@/lib/reportValidation";

type SubmitState = "idle" | "submitting" | "success" | "error" | "rate_limited";

export default function ReportPage() {
  const { t } = useI18n();
  const [coords, setCoords] = useState<{ lat: number; lon: number } | null>(null);
  const [depth, setDepth] = useState<DepthCategory>("ankle");
  const [notes, setNotes] = useState("");
  const [hadPhoto, setHadPhoto] = useState(false);
  const [state, setState] = useState<SubmitState>("idle");
  const [locating, setLocating] = useState(false);

  const useMyLocation = () => {
    if (!navigator.geolocation) return;
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setCoords({ lat: pos.coords.latitude, lon: pos.coords.longitude });
        setLocating(false);
      },
      () => setLocating(false),
      { enableHighAccuracy: false, timeout: 10000 },
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!coords) return;
    setState("submitting");
    try {
      const res = await fetch("/api/report", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ lat: coords.lat, lon: coords.lon, depth_category: depth, notes, had_photo: hadPhoto }),
      });
      if (res.status === 429) setState("rate_limited");
      else if (!res.ok) setState("error");
      else {
        setState("success");
        setNotes("");
        setHadPhoto(false);
      }
    } catch {
      setState("error");
    }
  };

  if (state === "success") {
    return (
      <div className="mx-auto max-w-md px-4 py-10 text-center">
        <p className="text-lg font-medium text-slate-900">{t("report.success")}</p>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-md px-4 py-6">
      <h1 className="text-lg font-semibold text-slate-900">{t("report.title")}</h1>
      <p className="mt-1 text-sm text-slate-600">{t("report.subtitle")}</p>

      <form onSubmit={handleSubmit} className="mt-4 space-y-4">
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-700">{t("report.location")}</label>
          <button
            type="button"
            onClick={useMyLocation}
            disabled={locating}
            className="w-full rounded-md border border-[var(--brand)]/30 px-3 py-2 text-sm font-medium text-[var(--brand)] disabled:opacity-60"
          >
            {coords ? `${coords.lat.toFixed(4)}, ${coords.lon.toFixed(4)}` : locating ? "…" : "📍"}
          </button>
          <p className="mt-1 text-xs text-slate-500">{t("report.locationNote")}</p>
        </div>

        <fieldset>
          <legend className="mb-1 text-sm font-medium text-slate-700">{t("report.depth")}</legend>
          <div className="flex gap-2">
            {(["ankle", "knee", "waist"] as DepthCategory[]).map((d) => (
              <label
                key={d}
                className={`flex-1 cursor-pointer rounded-md border px-2 py-2 text-center text-sm ${
                  depth === d ? "border-[var(--brand)] bg-[var(--brand)]/10 font-medium" : "border-black/10"
                }`}
              >
                <input type="radio" name="depth" value={d} checked={depth === d} onChange={() => setDepth(d)} className="sr-only" />
                {t(`report.depth${d.charAt(0).toUpperCase() + d.slice(1)}`)}
              </label>
            ))}
          </div>
        </fieldset>

        <div>
          <label className="mb-1 block text-sm font-medium text-slate-700">{t("report.photo")}</label>
          <input
            type="file"
            accept="image/*"
            onChange={(e) => setHadPhoto(Boolean(e.target.files?.length))}
            className="block w-full text-sm"
          />
          <p className="mt-1 text-xs text-slate-500">{t("report.photoNote")}</p>
        </div>

        <div>
          <label className="mb-1 block text-sm font-medium text-slate-700">{t("report.notes")}</label>
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            maxLength={500}
            rows={3}
            className="w-full rounded-md border border-black/10 px-2 py-1.5 text-sm"
          />
        </div>

        <div className="rounded-md bg-slate-50 p-3 text-xs text-slate-600">
          <strong>{t("report.privacyTitle")}:</strong> {t("report.privacyText")}
        </div>

        {state === "error" && <p className="text-sm text-red-600">{t("report.invalid")}</p>}
        {state === "rate_limited" && <p className="text-sm text-red-600">{t("report.rateLimited")}</p>}

        <button
          type="submit"
          disabled={!coords || state === "submitting"}
          className="w-full rounded-md bg-[var(--brand)] px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-60"
        >
          {t("report.submit")}
        </button>
      </form>
    </div>
  );
}
