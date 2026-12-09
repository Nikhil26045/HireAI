import Card from "@/components/ui/Card";
import type { CategoryScores } from "@/types/scoring";

interface CategoryBarsProps {
  categories: CategoryScores;
}

const CATEGORY_ITEMS: Array<{ key: keyof CategoryScores; label: string }> = [
  { key: "resume", label: "Resume" },
  { key: "job_matching", label: "Job Matching" },
  { key: "interview", label: "Interview" },
];

export default function CategoryBars({ categories }: CategoryBarsProps) {
  return (
    <Card className="border-neutral-200 bg-white p-6 shadow-sm">
      <h2 className="text-base font-bold text-navy-900">Category Breakdown</h2>
      <p className="mt-1 text-xs text-neutral-500">
        Individual stage scores on a 0 to 100 scale.
      </p>

      <div className="mt-5 space-y-4">
        {CATEGORY_ITEMS.map(({ key, label }) => {
          const value = categories[key];
          const clamped =
            value !== null ? Math.max(0, Math.min(100, value)) : 0;

          return (
            <div key={key} className="space-y-1.5">
              <div className="flex items-center justify-between text-sm">
                <span className="font-medium text-neutral-800">{label}</span>
                {value !== null ? (
                  <span className="font-semibold text-navy-900">
                    {value.toFixed(1)} / 100
                  </span>
                ) : (
                  <span className="text-xs italic text-neutral-400">
                    Not evaluated yet
                  </span>
                )}
              </div>

              <div
                role="progressbar"
                aria-label={`${label} score`}
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={value !== null ? Math.round(clamped) : 0}
                aria-valuetext={
                  value !== null
                    ? `${value.toFixed(1)} out of 100`
                    : "Not evaluated yet"
                }
                className="h-2.5 w-full overflow-hidden rounded-full bg-neutral-100"
              >
                {value !== null && (
                  <div
                    className="h-full rounded-full bg-accent-600 transition-all duration-300"
                    style={{ width: `${clamped}%` }}
                  />
                )}
              </div>
            </div>
          );
        })}
      </div>
    </Card>
  );
}
