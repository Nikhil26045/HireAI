"""
Run all sample candidates through:
  feature_adapter -> build_score_request -> score_candidate_payload
and write validation/results.csv.
"""

import csv
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

PROTOTYPE_DIR = Path(__file__).resolve().parent.parent
if str(PROTOTYPE_DIR) not in sys.path:
    sys.path.insert(0, str(PROTOTYPE_DIR))

from feature_adapter import (
    build_score_request,
    from_ai_evaluations,
    from_match_result,
    from_parsed_resume,
)
from score_service import score_candidate_payload
from scoring_schema import CandidateScoreRequest, CandidateScoreResponse
from validation.sample_candidates import SAMPLE_CANDIDATES, SAMPLE_JOB


def score_sample_candidate(
    cand: Dict[str, Any],
) -> Tuple[CandidateScoreRequest, CandidateScoreResponse, List[str]]:
    """Run one sample candidate through the full adapter + scoring chain."""
    resume_part = from_parsed_resume(
        cand.get("parsed_data"), SAMPLE_JOB, SAMPLE_JOB["requirements"]
    )
    match_part = from_match_result(cand.get("match_result"))
    interview_part = from_ai_evaluations(
        cand.get("evaluations"),
        expected_count=cand.get("expected_interview_count"),
    )

    request, adapter_flags = build_score_request(
        candidate_id=cand["candidate_id"],
        resume_part=resume_part,
        match_part=match_part,
        interview_part=interview_part,
    )

    # Attach protected demographic fields if present (build_score_request does not
    # accept them directly, so we attach them on CandidateScoreRequest).
    protected = cand.get("protected_fields")
    if protected:
        request = request.model_copy(update=protected)

    response = score_candidate_payload(request)
    all_flags = list(dict.fromkeys(adapter_flags + list(response.flags)))
    return request, response, all_flags


def run_all() -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for cand in SAMPLE_CANDIDATES:
        req, resp, all_flags = score_sample_candidate(cand)
        rows.append(
            {
                "candidate_id": cand["candidate_id"],
                "expected_group": cand["expected_group"],
                "expected_status": cand["expected_status"],
                "skills_relevance": req.skills_relevance,
                "relevant_experience": req.relevant_experience,
                "education_relevance": req.education_relevance,
                "required_skills_matched": req.required_skills_matched,
                "missing_required_skills": req.missing_required_skills,
                "overall_jd_relevance": req.overall_jd_relevance,
                "interview_answer_relevance": req.interview_answer_relevance,
                "communication_assessment": req.communication_assessment,
                "resume_score": resp.category_scores.resume,
                "job_matching_score": resp.category_scores.job_matching,
                "interview_score": resp.category_scores.interview,
                "overall_candidate_score": resp.overall_candidate_score,
                "pre_interview_score": resp.pre_interview_score,
                "evaluation_status": resp.evaluation_status,
                "scoring_engine": resp.scoring_engine,
                "flags": "; ".join(all_flags),
            }
        )

    out_csv = Path(__file__).resolve().parent / "results.csv"
    fieldnames = list(rows[0].keys())
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return rows


if __name__ == "__main__":
    results = run_all()
    print(f"Wrote {len(results)} rows to validation/results.csv")
