import Link from "next/link";
import { ArrowLeft, Info } from "lucide-react";
import RecruiterLayout from "@/components/layouts/RecruiterLayout";
import Card from "@/components/ui/Card";
import ScoreCard from "@/components/dashboard/scoring/ScoreCard";
import CategoryBars from "@/components/dashboard/scoring/CategoryBars";
import WhyThisScorePanel from "@/components/dashboard/scoring/WhyThisScorePanel";
import { getCandidateScore } from "@/lib/candidateScoring";
import { INITIAL_CANDIDATES } from "@/lib/recruiterData";

interface CandidateScorePageProps {
  params: Promise<{ id: string }>;
}

export default async function CandidateScorePage({
  params,
}: CandidateScorePageProps) {
  const { id } = await params;
  const candidate = INITIAL_CANDIDATES.find((c) => c.id === id) ?? null;
  const score = await getCandidateScore(id);

  return (
    <RecruiterLayout>
      <div className="mx-auto max-w-5xl space-y-6">
        {/* Back navigation */}
        <div>
          <Link
            href="/dashboard/candidates"
            className="inline-flex items-center gap-1.5 text-sm font-medium text-accent-600 hover:text-accent-700"
          >
            <ArrowLeft size={16} />
            Back to Candidates
          </Link>
        </div>

        {/* Demo data banner (remove in one place when live API is connected) */}
        <div className="flex items-center gap-2 rounded-xl border border-blue-200 bg-blue-50 px-4 py-2.5 text-xs font-medium text-navy-900">
          <Info size={15} className="shrink-0 text-accent-600" />
          <span>Demo data. Scores will come from the live scoring API.</span>
        </div>

        {/* Candidate Header */}
        <div className="flex flex-col gap-1">
          <span className="text-xs font-bold uppercase tracking-wider text-accent-600">
            Candidate Score Breakdown
          </span>
          <h1 className="text-2xl font-bold tracking-tight text-navy-900 sm:text-3xl">
            {candidate ? candidate.name : `Candidate ${id}`}
          </h1>
          {candidate && (
            <p className="text-sm text-neutral-500">
              {candidate.position} &middot; {candidate.email}
            </p>
          )}
        </div>

        {/* Empty State vs Score Breakdown */}
        {!score ? (
          <Card className="border-neutral-200 bg-white p-8 text-center shadow-sm">
            <h2 className="text-base font-bold text-navy-900">
              No scoring data available
            </h2>
            <p className="mt-1.5 text-sm text-neutral-500">
              We could not find an evaluation score for candidate{" "}
              <span className="font-mono font-medium">{id}</span>.
            </p>
          </Card>
        ) : (
          <div className="space-y-6">
            <ScoreCard score={score} />
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
              <CategoryBars categories={score.category_scores} />
              <WhyThisScorePanel
                humanSummary={score.human_summary}
                featureContributions={score.feature_contributions}
                flags={score.flags}
              />
            </div>
          </div>
        )}
      </div>
    </RecruiterLayout>
  );
}
