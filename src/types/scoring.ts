export type EvaluationStatus =
  | "COMPLETED"
  | "INTERVIEW_PENDING"
  | "PARTIAL"
  | "INCOMPLETE";

export interface CategoryScores {
  resume: number | null;
  job_matching: number | null;
  interview: number | null;
}

export interface FeatureContributions {
  skills_relevance?: number;
  relevant_experience?: number;
  education_relevance?: number;
  required_skills_matched?: number;
  missing_required_skills?: number;
  overall_jd_relevance?: number;
  interview_answer_relevance?: number;
  communication_assessment?: number;
  intercept?: number;
  [key: string]: number | undefined;
}

export interface CandidateScoreResponse {
  candidate_id: string;
  evaluation_status: EvaluationStatus;
  is_complete: boolean;
  overall_candidate_score: number | null;
  pre_interview_score: number | null;
  category_scores: CategoryScores;
  feature_contributions: FeatureContributions | null;
  scoring_engine: "ml-ridge" | "rule-based-fallback" | string;
  model_version: string | null;
  flags: string[];
  human_summary: string;
}

export const FEATURE_LABELS: Record<string, string> = {
  skills_relevance: "Skills relevance",
  relevant_experience: "Relevant experience",
  education_relevance: "Education relevance",
  required_skills_matched: "Required skills matched",
  missing_required_skills: "Missing required skills",
  overall_jd_relevance: "Overall job description relevance",
  interview_answer_relevance: "Interview answer relevance",
  communication_assessment: "Communication assessment",
  intercept: "Base points (intercept)",
};

export function getFeatureLabel(key: string): string {
  return FEATURE_LABELS[key] ?? key.replace(/_/g, " ");
}
