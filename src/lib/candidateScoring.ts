import type { CandidateScoreResponse } from "@/types/scoring";

/**
 * Mock scoring responses based on ml_experiments/candidate_scoring_prototype/API_CONTRACT.md,
 * keyed by existing mock candidate IDs from src/lib/recruiterData.ts.
 */
export const MOCK_CANDIDATE_SCORES: Record<string, CandidateScoreResponse> = {
  "cand-2": {
    candidate_id: "cand-2",
    evaluation_status: "COMPLETED",
    is_complete: true,
    overall_candidate_score: 80.52,
    pre_interview_score: null,
    category_scores: {
      resume: 81.75,
      job_matching: 80.8,
      interview: 80.45,
    },
    feature_contributions: {
      skills_relevance: 13.2862,
      relevant_experience: 10.9716,
      education_relevance: 4.5036,
      required_skills_matched: 10.9342,
      missing_required_skills: -1.3591,
      overall_jd_relevance: 11.5567,
      interview_answer_relevance: 14.8797,
      communication_assessment: 8.9584,
      intercept: 6.9021,
    },
    scoring_engine: "ml-ridge",
    model_version: "v1.0-ml-proxy",
    flags: [],
    human_summary:
      "Strong overall evaluation across resume, job match, and interview.",
  },
  "cand-1": {
    candidate_id: "cand-1",
    evaluation_status: "INTERVIEW_PENDING",
    is_complete: false,
    overall_candidate_score: null,
    pre_interview_score: 81.28,
    category_scores: {
      resume: 81.75,
      job_matching: 80.8,
      interview: null,
    },
    feature_contributions: null,
    scoring_engine: "rule-based-fallback",
    model_version: "v1.0-pre-interview",
    flags: [
      "Fallback value used for feature 'interview_answer_relevance' in category 'interview'.",
      "Fallback value used for feature 'communication_assessment' in category 'interview'.",
    ],
    human_summary: "Strong resume and job match; interview pending.",
  },
  "cand-4": {
    candidate_id: "cand-4",
    evaluation_status: "PARTIAL",
    is_complete: false,
    overall_candidate_score: null,
    pre_interview_score: null,
    category_scores: {
      resume: null,
      job_matching: 80.8,
      interview: null,
    },
    feature_contributions: null,
    scoring_engine: "rule-based-fallback",
    model_version: null,
    flags: [
      "Fallback value used for feature 'relevant_experience' in category 'resume'.",
      "Fallback value used for feature 'education_relevance' in category 'resume'.",
      "Fallback value used for feature 'interview_answer_relevance' in category 'interview'.",
      "Fallback value used for feature 'communication_assessment' in category 'interview'.",
    ],
    human_summary:
      "Partial evaluation data available; awaiting remaining stage inputs.",
  },
  "cand-5": {
    candidate_id: "cand-5",
    evaluation_status: "INCOMPLETE",
    is_complete: false,
    overall_candidate_score: null,
    pre_interview_score: null,
    category_scores: {
      resume: null,
      job_matching: null,
      interview: null,
    },
    feature_contributions: null,
    scoring_engine: "rule-based-fallback",
    model_version: null,
    flags: [
      "Fallback value used for feature 'skills_relevance' in category 'resume'.",
      "Fallback value used for feature 'relevant_experience' in category 'resume'.",
      "Fallback value used for feature 'education_relevance' in category 'resume'.",
      "Fallback value used for feature 'required_skills_matched' in category 'job_matching'.",
      "Fallback value used for feature 'missing_required_skills' in category 'job_matching'.",
      "Fallback value used for feature 'overall_jd_relevance' in category 'job_matching'.",
      "Fallback value used for feature 'interview_answer_relevance' in category 'interview'.",
      "Fallback value used for feature 'communication_assessment' in category 'interview'.",
    ],
    human_summary: "Insufficient evaluation data to compute an overall score.",
  },
};

/**
 * Single data-loading function for candidate scoring.
 * Replace the mock lookup below with a real fetch() to /api/v1/score when ready.
 */
export async function getCandidateScore(
  candidateId: string
): Promise<CandidateScoreResponse | null> {
  return MOCK_CANDIDATE_SCORES[candidateId] ?? null;
}
