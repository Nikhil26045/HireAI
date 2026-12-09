import Card from "@/components/ui/Card";
import Badge from "@/components/ui/Badge";
import type { CandidateScoreResponse, EvaluationStatus } from "@/types/scoring";

interface ScoreCardProps {
  score: CandidateScoreResponse;
}

function getStatusBadge(status: EvaluationStatus) {
  switch (status) {
    case "COMPLETED":
      return <Badge variant="success">Status: COMPLETED</Badge>;
    case "INTERVIEW_PENDING":
      return <Badge variant="warning">Status: INTERVIEW_PENDING</Badge>;
    case "PARTIAL":
      return <Badge variant="warning">Status: PARTIAL</Badge>;
    case "INCOMPLETE":
      return <Badge variant="error">Status: INCOMPLETE</Badge>;
  }
}

export default function ScoreCard({ score }: ScoreCardProps) {
  const hasFinalScore =
    score.evaluation_status === "COMPLETED" &&
    score.overall_candidate_score !== null;
  const hasPreInterviewScore =
    !hasFinalScore && score.pre_interview_score !== null;

  const displayedScore = hasFinalScore
    ? score.overall_candidate_score
    : hasPreInterviewScore
    ? score.pre_interview_score
    : null;

  const scoreLabel = hasFinalScore
    ? "Overall Candidate Score"
    : hasPreInterviewScore
    ? "Pre-interview score"
    : "Overall Candidate Score";

  return (
    <Card className="border-neutral-200 bg-white p-6 shadow-sm">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <p className="text-xs font-bold uppercase tracking-wider text-accent-600">
            {scoreLabel}
          </p>
          <div className="mt-2 flex items-baseline gap-2">
            {displayedScore !== null ? (
              <>
                <span className="text-4xl font-bold tracking-tight text-navy-900">
                  {displayedScore.toFixed(2)}
                </span>
                <span className="text-sm font-medium text-neutral-500">
                  / 100
                </span>
              </>
            ) : (
              <span className="text-2xl font-semibold text-neutral-400">
                Not available yet
              </span>
            )}
          </div>
          {hasPreInterviewScore && (
            <p className="mt-1.5 text-xs text-neutral-600">
              Based on 50% Resume + 50% Job Matching while interview is pending.
            </p>
          )}
        </div>

        <div className="flex flex-col items-start gap-2 sm:items-end">
          {getStatusBadge(score.evaluation_status)}
          <div className="text-xs text-neutral-500">
            Engine:{" "}
            <span className="font-medium text-neutral-700">
              {score.scoring_engine}
            </span>
            {score.model_version && (
              <>
                {" "}
                &middot;{" "}
                <span className="font-medium text-neutral-700">
                  {score.model_version}
                </span>
              </>
            )}
          </div>
        </div>
      </div>
    </Card>
  );
}
