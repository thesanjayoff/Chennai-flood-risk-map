"use client";

import { useI18n } from "@/lib/i18n";
import { useFetchJson } from "@/lib/useFetchJson";
import { EmergencyInfo } from "@/components/EmergencyInfo";

interface EvaluationFull {
  ml_evaluation: {
    event_holdout: {
      train_events: string[];
      test_event: string;
      random_forest: Record<string, unknown>;
    };
    baseline_comparison: Record<string, { auc: number; pr_auc: number; top20_capture: number }>;
  };
  dem_comparison: {
    selected_dem: string;
    selection_reason: string;
    vertical_error_by_dem: Record<string, { rmse_m: number }>;
  };
  notes: string;
}

export default function MethodPage() {
  const { t, tList } = useI18n();
  const { data: evaluation } = useFetchJson<EvaluationFull>("/data/evaluation.json");

  return (
    <div className="mx-auto max-w-3xl space-y-6 px-4 py-6">
      <h1 className="text-lg font-semibold text-slate-900">{t("method.title")}</h1>

      <section>
        <h2 className="font-semibold text-slate-900">{t("method.whatThisIs")}</h2>
        <p className="mt-1 text-sm text-slate-700">{t("method.whatThisIsText")}</p>
      </section>

      <section>
        <h2 className="font-semibold text-slate-900">{t("method.whatThisIsNot")}</h2>
        <ul className="mt-1 list-disc space-y-1 pl-4 text-sm text-slate-700">
          {tList("method.whatThisIsNotList").map((item, i) => (
            <li key={i}>{item}</li>
          ))}
        </ul>
      </section>

      {evaluation && (
        <section>
          <h2 className="font-semibold text-slate-900">{t("method.evaluationResults")}</h2>
          <p className="mt-1 text-xs italic text-slate-500">{evaluation.notes}</p>

          <div className="mt-2 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="text-slate-500">
                  <th className="py-1 pr-2">Model / baseline</th>
                  <th className="py-1 pr-2">AUC</th>
                  <th className="py-1 pr-2">PR-AUC</th>
                  <th className="py-1">Top-20% capture</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(evaluation.ml_evaluation.baseline_comparison).map(([name, m]) => (
                  <tr key={name} className="border-t border-black/5">
                    <td className="py-1.5 pr-2 font-medium">{name}</td>
                    <td className="py-1.5 pr-2">{m.auc?.toFixed(3)}</td>
                    <td className="py-1.5 pr-2">{m.pr_auc?.toFixed(3)}</td>
                    <td className="py-1.5">{(m.top20_capture * 100)?.toFixed(0)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="mt-1 text-xs text-slate-500">
              Event-based hold-out: trained on {evaluation.ml_evaluation.event_holdout.train_events.join(", ")}, tested on{" "}
              {evaluation.ml_evaluation.event_holdout.test_event}.
            </p>
          </div>

          <h3 className="mt-3 text-sm font-semibold text-slate-800">DEM comparison</h3>
          <p className="text-xs text-slate-600">
            Selected DEM: <strong>{evaluation.dem_comparison.selected_dem}</strong> ({evaluation.dem_comparison.selection_reason})
          </p>
          <ul className="mt-1 text-xs text-slate-600">
            {Object.entries(evaluation.dem_comparison.vertical_error_by_dem).map(([name, e]) => (
              <li key={name}>
                {name}: RMSE {e.rmse_m} m
              </li>
            ))}
          </ul>
        </section>
      )}

      <section>
        <h2 className="font-semibold text-slate-900">{t("method.knownLimitations")}</h2>
        <ul className="mt-1 list-disc space-y-1 pl-4 text-sm text-slate-700">
          {tList("method.limitationsList").map((item, i) => (
            <li key={i}>{item}</li>
          ))}
        </ul>
      </section>

      <section>
        <h2 className="font-semibold text-slate-900">{t("method.ethics")}</h2>
        <p className="mt-1 text-sm text-slate-700">{t("method.ethicsText")}</p>
      </section>

      <EmergencyInfo />
    </div>
  );
}
