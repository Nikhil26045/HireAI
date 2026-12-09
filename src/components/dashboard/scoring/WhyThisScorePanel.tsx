import Card from "@/components/ui/Card";
import { Info, AlertTriangle, CheckCircle2 } from "lucide-react";
import {
  getFeatureLabel,
  type FeatureContributions,
} from "@/types/scoring";

interface WhyThisScorePanelProps {
  humanSummary: string;
  featureContributions: FeatureContributions | null;
  flags: string[];
}

export default function WhyThisScorePanel({
  humanSummary,
  featureContributions,
  flags,
}: WhyThisScorePanelProps) {
  const entries = featureContributions
    ? Object.entries(featureContributions).filter(
        ([key, val]) => key !== "intercept" && typeof val === "number"
      )
    : [];
  const intercept =
    featureContributions && typeof featureContributions.intercept === "number"
      ? featureContributions.intercept
      : null;

  const totalPoints =
    entries.reduce((sum, [, val]) => sum + (val ?? 0), 0) +
    (intercept ?? 0);

  return (
    <div className="space-y-6">
      {/* Human Summary */}
      <Card className="border-neutral-200 bg-white p-6 shadow-sm">
        <div className="flex items-start gap-3">
          <Info size={18} className="mt-0.5 shrink-0 text-accent-600" />
          <div>
            <h2 className="text-base font-bold text-navy-900">
              Evaluation Summary
            </h2>
            <p className="mt-1.5 text-sm leading-relaxed text-neutral-700">
              {humanSummary}
            </p>
          </div>
        </div>
      </Card>

      {/* Why this score */}
      <Card className="border-neutral-200 bg-white p-6 shadow-sm">
        <h2 className="text-base font-bold text-navy-900">Why this score</h2>
        <p className="mt-1 text-xs text-neutral-500">
          Point contributions from each evaluated factor.
        </p>

        {entries.length > 0 ? (
          <div className="mt-4 divide-y divide-neutral-100">
            {entries.map(([key, val]) => {
              const num = val ?? 0;
              const sign = num >= 0 ? "+" : "";
              return (
                <div
                  key={key}
                  className="flex items-center justify-between py-2.5 text-sm"
                >
                  <span className="text-neutral-700">
                    {getFeatureLabel(key)}
                  </span>
                  <span
                    className={`font-semibold tabular-nums ${
                      num >= 0 ? "text-emerald-700" : "text-rose-700"
                    }`}
                  >
                    {sign}
                    {num.toFixed(2)} pts
                  </span>
                </div>
              );
            })}

            {intercept !== null && (
              <div className="flex items-center justify-between py-2.5 text-sm text-neutral-600">
                <span>{getFeatureLabel("intercept")}</span>
                <span className="font-semibold tabular-nums">
                  {intercept >= 0 ? "+" : ""}
                  {intercept.toFixed(2)} pts
                </span>
              </div>
            )}

            <div className="flex items-center justify-between pt-3 text-sm font-bold text-navy-900">
              <span>Total raw model points</span>
              <span className="tabular-nums">{totalPoints.toFixed(2)} pts</span>
            </div>
          </div>
        ) : (
          <p className="mt-4 text-sm italic text-neutral-500">
            Per-feature point breakdown is only available when all stages are
            completed and scored by the ML model.
          </p>
        )}
      </Card>

      {/* Audit Flags */}
      <Card className="border-neutral-200 bg-white p-6 shadow-sm">
        <h2 className="text-base font-bold text-navy-900">Audit Flags</h2>
        {flags.length > 0 ? (
          <ul className="mt-3 space-y-2">
            {flags.map((flag, idx) => (
              <li
                key={idx}
                className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50/60 px-3 py-2 text-xs text-amber-900"
              >
                <AlertTriangle
                  size={14}
                  className="mt-0.5 shrink-0 text-amber-600"
                />
                <span>{flag}</span>
              </li>
            ))}
          </ul>
        ) : (
          <div className="mt-3 flex items-center gap-2 text-sm text-emerald-700">
            <CheckCircle2 size={16} className="shrink-0" />
            <span>No audit flags recorded.</span>
          </div>
        )}
      </Card>

      {/* Decision Support Disclaimer */}
      <p className="rounded-lg border border-blue-100 bg-blue-50/70 px-4 py-3 text-xs font-medium text-navy-900">
        Scores assist human decisions; they do not decide hiring.
      </p>
    </div>
  );
}
