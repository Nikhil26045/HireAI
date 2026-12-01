#!/usr/bin/env python3
"""
HireAI - Candidate Scoring Service Layer
========================================
Author: Member 3 (Candidate Scoring Model & Recruiter Frontend)
Project: HireAI - AI-Based Candidate Evaluation System

Thin mapping layer between the FastAPI router (scoring_schema.py) and
the ML scoring engine (scoring_model.py). Contains no duplicated scoring logic.
"""

from typing import Optional
from scoring_model import score_candidate_ml
from scoring_schema import CandidateScoreRequest, CandidateScoreResponse, CategoryScores


def _build_human_summary(
    evaluation_status: str,
    overall_score: Optional[float],
    pre_interview_score: Optional[float],
) -> str:
    """
    Generate a short, neutral, rule-based summary for recruiters.
    Never uses decision/judgment words (hire, reject, recommend, select, fail).
    """
    if evaluation_status == "COMPLETED" and overall_score is not None:
        if overall_score >= 75.0:
            return "Strong overall evaluation across resume, job match, and interview."
        if overall_score >= 50.0:
            return "Moderate overall evaluation across resume, job match, and interview."
        return "Low overall evaluation across resume, job match, and interview."

    if evaluation_status == "INTERVIEW_PENDING" and pre_interview_score is not None:
        if pre_interview_score >= 75.0:
            return "Strong resume and job match; interview pending."
        if pre_interview_score >= 50.0:
            return "Moderate resume and job match; interview pending."
        return "Limited resume and job match; interview pending."

    if evaluation_status == "PARTIAL":
        return "Partial evaluation data available; awaiting remaining stage inputs."

    return "Insufficient evaluation data to compute an overall score."


def _map_scoring_engine(raw_engine: str) -> str:
    """Normalize internal engine identifier to API contract values."""
    if raw_engine == "scikit_learn_ridge":
        return "ml-ridge"
    return "rule-based-fallback"


def score_candidate_payload(request: CandidateScoreRequest) -> CandidateScoreResponse:
    """
    Score a validated CandidateScoreRequest using score_candidate_ml and
    map the result into CandidateScoreResponse.
    """
    raw_result = score_candidate_ml(request.model_dump())

    eval_status = raw_result["evaluation_status"]
    overall_score = raw_result.get("overall_candidate_score")
    pre_interview_score = raw_result.get("pre_interview_score")
    cat = raw_result.get("category_scores", {})

    return CandidateScoreResponse(
        candidate_id=raw_result["candidate_id"],
        evaluation_status=eval_status,
        is_complete=(eval_status == "COMPLETED"),
        overall_candidate_score=overall_score,
        pre_interview_score=pre_interview_score,
        category_scores=CategoryScores(
            resume=cat.get("resume_score"),
            job_matching=cat.get("job_match_score"),
            interview=cat.get("interview_score"),
        ),
        feature_contributions=raw_result.get("feature_contributions"),
        scoring_engine=_map_scoring_engine(raw_result.get("scoring_engine", "none")),
        model_version=raw_result.get("model_version"),
        flags=raw_result.get("fallbacks_applied", []),
        human_summary=_build_human_summary(
            eval_status,
            overall_score,
            pre_interview_score,
        ),
    )
