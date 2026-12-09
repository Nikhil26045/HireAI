"""
HireAI - Feature Adapter (Part 1: Job Matching & Interview Features)
===================================================================
Pure Python functions that convert backend service outputs into normalized
[0.0, 1.0] features for the Candidate Scoring Model.

No database access and no imports from backend/.
"""

import math
from typing import Any, Dict, List, Optional, Tuple

# Backend JobRequirement.importance is an integer in [1, 5].
# Requirements with importance >= 4 (top two levels) are treated as critical.
CRITICAL_IMPORTANCE_THRESHOLD = 4


def _is_valid_number(value: Any) -> bool:
    """Return True if value is a finite int/float and NOT a bool."""
    if isinstance(value, bool):
        return False
    if not isinstance(value, (int, float)):
        return False
    return math.isfinite(float(value))


def _clamp_01(value: float, feature_name: str, notes: List[str]) -> float:
    """Clamp a float to [0.0, 1.0] and record a note if clamping occurred."""
    if value < 0.0:
        notes.append(f"Clamped '{feature_name}' from {value:.4f} to 0.0.")
        return 0.0
    if value > 1.0:
        notes.append(f"Clamped '{feature_name}' from {value:.4f} to 1.0.")
        return 1.0
    return float(value)


def from_match_result(
    match: Optional[Dict[str, Any]],
) -> Tuple[Dict[str, Optional[float]], List[str]]:
    """
    Convert backend `calculate_match_score()` output into 3 scoring features.

    Why each formula was chosen (in simple words):
    - `required_skills_matched` = matched_weight / total_weight:
      Measures the weighted fraction of job requirements the candidate met.
      Returns None if total_weight is missing or <= 0.
    - `overall_jd_relevance` = score / 100:
      Converts the backend's 0-100 match score into the 0-1 scale expected by
      the ML model. Returns None if score is missing.
    - `missing_required_skills` = unmatched critical / total critical
      (where critical means importance >= 4 on the backend's 1-5 scale):
      Instead of repeating `1 - required_skills_matched`, this specifically
      tracks whether the candidate missed high-importance requirements.
      Returns None if there are no requirements at all, or 0.0 with a note
      "no critical requirements" if no requirement has importance >= 4.
    """
    notes: List[str] = []
    features: Dict[str, Optional[float]] = {
        "required_skills_matched": None,
        "missing_required_skills": None,
        "overall_jd_relevance": None,
    }

    if not isinstance(match, dict):
        return features, notes

    # 1. required_skills_matched
    total_weight = match.get("total_weight")
    matched_weight = match.get("matched_weight")
    if (
        _is_valid_number(total_weight)
        and float(total_weight) > 0.0
        and _is_valid_number(matched_weight)
    ):
        ratio = float(matched_weight) / float(total_weight)
        features["required_skills_matched"] = _clamp_01(
            ratio, "required_skills_matched", notes
        )

    # 2. overall_jd_relevance
    score = match.get("score")
    if _is_valid_number(score):
        features["overall_jd_relevance"] = _clamp_01(
            float(score) / 100.0, "overall_jd_relevance", notes
        )

    # 3. missing_required_skills (absolute threshold: importance >= 4 on 1-5 scale)
    matched_reqs = match.get("matched_requirements") or []
    unmatched_reqs = match.get("unmatched_requirements") or []
    all_reqs = list(matched_reqs) + list(unmatched_reqs)

    if len(all_reqs) > 0:
        critical_matched = [
            r
            for r in matched_reqs
            if isinstance(r, dict)
            and _is_valid_number(r.get("importance"))
            and float(r["importance"]) >= CRITICAL_IMPORTANCE_THRESHOLD
        ]
        critical_unmatched = [
            r
            for r in unmatched_reqs
            if isinstance(r, dict)
            and _is_valid_number(r.get("importance"))
            and float(r["importance"]) >= CRITICAL_IMPORTANCE_THRESHOLD
        ]
        total_critical = len(critical_matched) + len(critical_unmatched)

        if total_critical == 0:
            features["missing_required_skills"] = 0.0
            notes.append("no critical requirements")
        else:
            missing_ratio = len(critical_unmatched) / total_critical
            features["missing_required_skills"] = _clamp_01(
                missing_ratio, "missing_required_skills", notes
            )

    return features, notes


def from_ai_evaluations(
    evaluations: Optional[List[Dict[str, Any]]],
    expected_count: Optional[int] = None,
) -> Tuple[Dict[str, Optional[float]], List[str], int]:
    """
    Convert a list of backend `calculate_evaluation()` dicts into 2 interview features.

    Why each formula was chosen (in simple words):
    - `interview_answer_relevance` = mean(relevance_score) / 100:
      Averages the 0-100 relevance scores across all valid interview responses
      and scales to 0-1.
    - `communication_assessment` = mean(communication_score) / 100:
      Averages the 0-100 communication scores across all valid interview
      responses and scales to 0-1.
    - If `expected_count` is provided and fewer valid evaluations are present,
      both features return None with the note "interview not fully evaluated"
      so the caller can treat the candidate as INTERVIEW_PENDING.

    Returns (features_dict, notes, used_count).
    """
    notes: List[str] = []
    features: Dict[str, Optional[float]] = {
        "interview_answer_relevance": None,
        "communication_assessment": None,
    }

    if not evaluations:
        if expected_count is not None and expected_count > 0:
            notes.append("interview not fully evaluated")
        return features, notes, 0

    relevance_vals: List[float] = []
    communication_vals: List[float] = []
    skipped = 0

    for entry in evaluations:
        if not isinstance(entry, dict):
            skipped += 1
            continue
        rel = entry.get("relevance_score")
        comm = entry.get("communication_score")
        if not (_is_valid_number(rel) and _is_valid_number(comm)):
            skipped += 1
            continue
        relevance_vals.append(float(rel))
        communication_vals.append(float(comm))

    if skipped > 0:
        notes.append(f"Skipped {skipped} invalid or incomplete evaluation(s).")

    used_count = len(relevance_vals)

    if expected_count is not None and used_count < expected_count:
        notes.append("interview not fully evaluated")
        return features, notes, used_count

    if used_count == 0:
        return features, notes, 0

    mean_rel = (sum(relevance_vals) / used_count) / 100.0
    mean_comm = (sum(communication_vals) / used_count) / 100.0

    features["interview_answer_relevance"] = _clamp_01(
        mean_rel, "interview_answer_relevance", notes
    )
    features["communication_assessment"] = _clamp_01(
        mean_comm, "communication_assessment", notes
    )

    return features, notes, used_count
