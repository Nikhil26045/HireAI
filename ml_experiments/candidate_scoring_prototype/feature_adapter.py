"""
HireAI - Feature Adapter (Part 1: Job Matching & Interview Features)
===================================================================
Pure Python functions that convert backend service outputs into normalized
[0.0, 1.0] features for the Candidate Scoring Model.

No database access and no imports from backend/.
"""

import math
import re
from typing import Any, Dict, List, Optional, Tuple

from scoring_schema import CandidateScoreRequest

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


def _normalize_text(value: Any) -> str:
    """
    Normalize a skill or requirement string the same way as
    backend/app/services/resume_matching_service.py:
    lowercase, strip, replace chars outside [a-z0-9+#.- ] with space,
    and collapse whitespace.
    """
    if not isinstance(value, str) or not value:
        return ""
    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9+#.\- ]+", " ", value)
    value = re.sub(r"\s+", " ", value)
    return value


# Ordered from highest (5) to lowest (1) so that, e.g., "post graduation"
# is checked before "graduation". Whole-word/boundary regexes prevent
# substrings like "b.e" or "ma" from matching inside unrelated words.
_EDUCATION_LEVEL_PATTERNS: Tuple[Tuple[int, Tuple[re.Pattern[str], ...]], ...] = (
    (
        5,
        (
            re.compile(r"\b(?:doctorate|ph\.?\s*d)\b", re.IGNORECASE),
        ),
    ),
    (
        4,
        (
            re.compile(
                r"\b(?:m\.?\s*tech|m\.?\s*sc|m\.?\s*e|mca|mba|master(?:'s|s)?|post[\s\-]?graduation|postgraduate)\b",
                re.IGNORECASE,
            ),
        ),
    ),
    (
        3,
        (
            re.compile(
                r"\b(?:b\.?\s*tech|b\.?\s*sc|b\.?\s*e|bca|bachelor(?:'s|s)?|graduation)\b",
                re.IGNORECASE,
            ),
        ),
    ),
    (
        2,
        (
            re.compile(r"\b(?:diploma|associate)\b", re.IGNORECASE),
        ),
    ),
    (
        1,
        (
            re.compile(
                r"\b(?:10th|12th|intermediate|higher\s+secondary|high\s+school)\b",
                re.IGNORECASE,
            ),
        ),
    ),
)


def _extract_education_levels(text: str) -> List[int]:
    """
    Return all ordinal education levels (1..5) matched in `text` using
    whole-word regexes, checked from highest level to lowest.
    """
    if not isinstance(text, str) or not text.strip():
        return []
    levels: List[int] = []
    # Mask matched spans so "post graduation" does not also trigger "graduation".
    remaining = text
    for level, patterns in _EDUCATION_LEVEL_PATTERNS:
        for pattern in patterns:
            if pattern.search(remaining):
                levels.append(level)
                remaining = pattern.sub(" ", remaining)
    return levels


def from_parsed_resume(
    parsed_data: Optional[Dict[str, Any]],
    job: Optional[Dict[str, Any]],
    requirements: Optional[List[Dict[str, Any]]],
) -> Tuple[Dict[str, Optional[float]], List[str]]:
    """
    Convert parsed resume data, job metadata, and job requirements (all plain
    dicts, no SQLAlchemy imports) into 3 normalized [0.0, 1.0] resume features.

    Expected dict keys:
    - `parsed_data`: `skills` (list[str]), `total_experience_years` (int/float or None),
      `education` (list[dict] with `degree`, `level`, or `raw` keys).
    - `job`: `experience_min` (int/float), `education_requirement` (str).
    - `requirements`: list of dicts, each with `requirement_type` (str),
      `requirement_name` (str), and `importance` (int/float > 0; booleans rejected).

    Why each formula was chosen (in simple words):
    - `skills_relevance` = matched_skill_weight / total_skill_weight:
      Measures the importance-weighted share of the job's "skill"-type
      requirements that the candidate's parsed skills cover. Returns None if
      `parsed_data` is missing, `skills` key is missing, or the job has no
      valid skill-type requirements. An empty `skills` list (`[]`) from a
      parser that ran returns 0.0 with a note.
    - `relevant_experience` = min(total_experience_years / experience_min, 1.0):
      Compares the candidate's years of experience against the job's minimum
      requirement. Returns 1.0 if `experience_min == 0`. If `parsed_data` is a
      valid dict but `total_experience_years` is None (e.g. a fresher), it is
      treated as 0 years with the note "no experience found, treated as 0".
      Returns None if `parsed_data` or `job` or `experience_min` is missing.
    - `education_relevance`:
      Maps degree levels to an ordinal scale (1=10th/12th/intermediate,
      2=diploma, 3=bachelor/graduation, 4=master/post-graduation, 5=doctorate/phd).
      Uses the highest level found in `parsed_data["education"]` and the
      lowest level mentioned in `job["education_requirement"]` (the minimum
      acceptable). Returns 1.0 if candidate_level >= required_level; otherwise
      returns `candidate_level / required_level` (a simple chosen rule, not a
      learned value). Returns None if either is missing or unrecognized.
    """
    notes: List[str] = []
    features: Dict[str, Optional[float]] = {
        "skills_relevance": None,
        "relevant_experience": None,
        "education_relevance": None,
    }

    if not isinstance(parsed_data, dict):
        notes.append("parsed resume missing")
        return features, notes

    # 1. skills_relevance
    skills_raw = parsed_data.get("skills")
    if not isinstance(skills_raw, list):
        notes.append("skills missing in parsed resume")
    elif not isinstance(requirements, list):
        notes.append("job has no skill requirements; add requirements to enable scoring")
    else:
        skill_reqs = [
            r
            for r in requirements
            if isinstance(r, dict)
            and _normalize_text(r.get("requirement_type")) == "skill"
            and _is_valid_number(r.get("importance"))
            and float(r["importance"]) > 0.0
            and _normalize_text(r.get("requirement_name")) != ""
        ]
        if not skill_reqs:
            notes.append("job has no skill requirements; add requirements to enable scoring")
        elif len(skills_raw) == 0:
            features["skills_relevance"] = 0.0
            notes.append("no skills found in parsed resume, treated as 0.0")
        else:
            normalized_skills = {
                _normalize_text(s) for s in skills_raw if isinstance(s, str)
            }
            total_weight = sum(float(r["importance"]) for r in skill_reqs)
            matched_weight = sum(
                float(r["importance"])
                for r in skill_reqs
                if _normalize_text(r.get("requirement_name")) in normalized_skills
            )
            features["skills_relevance"] = _clamp_01(
                matched_weight / total_weight, "skills_relevance", notes
            )

    # 2. relevant_experience
    if not isinstance(job, dict):
        notes.append("job missing")
    else:
        exp_min = job.get("experience_min")
        if not (_is_valid_number(exp_min) and float(exp_min) >= 0.0):
            features["relevant_experience"] = 1.0
            notes.append("job does not specify minimum experience; treated as satisfied")
        else:
            required_years = float(exp_min)
            cand_years_raw = parsed_data.get("total_experience_years")
            if cand_years_raw is None:
                cand_years = 0.0
                notes.append("no experience found, treated as 0")
            elif _is_valid_number(cand_years_raw) and float(cand_years_raw) >= 0.0:
                cand_years = float(cand_years_raw)
            else:
                cand_years = None
                notes.append("invalid experience years in parsed resume")

            if cand_years is not None:
                if required_years == 0.0:
                    features["relevant_experience"] = 1.0
                else:
                    features["relevant_experience"] = _clamp_01(
                        min(cand_years / required_years, 1.0),
                        "relevant_experience",
                        notes,
                    )

    # 3. education_relevance
    if isinstance(job, dict):
        edu_req_text = job.get("education_requirement")
        req_levels = (
            _extract_education_levels(edu_req_text)
            if isinstance(edu_req_text, str)
            else []
        )
        if not req_levels:
            features["education_relevance"] = 1.0
            notes.append("job has no education requirement; treated as satisfied")
        else:
            edu_entries = parsed_data.get("education")
            if not isinstance(edu_entries, list) or len(edu_entries) == 0:
                notes.append("education not recognized in parsed resume")
            else:
                required_level = min(req_levels)
                cand_levels: List[int] = []
                for entry in edu_entries:
                    if not isinstance(entry, dict):
                        continue
                    for key in ("degree", "level", "raw"):
                        val = entry.get(key)
                        if isinstance(val, str):
                            cand_levels.extend(_extract_education_levels(val))
                if not cand_levels:
                    notes.append("education not recognized in parsed resume")
                else:
                    candidate_level = max(cand_levels)
                    if candidate_level >= required_level:
                        features["education_relevance"] = 1.0
                    else:
                        features["education_relevance"] = _clamp_01(
                            candidate_level / required_level,
                            "education_relevance",
                            notes,
                        )

    return features, notes


def build_score_request(
    candidate_id: str,
    resume_part: Optional[Tuple[Dict[str, Optional[float]], List[str]]] = None,
    match_part: Optional[Tuple[Dict[str, Optional[float]], List[str]]] = None,
    interview_part: Optional[Tuple[Dict[str, Optional[float]], List[str], int]] = None,
) -> Tuple[CandidateScoreRequest, List[str]]:
    """
    Combine the outputs of `from_parsed_resume`, `from_match_result`, and
    `from_ai_evaluations` into a `CandidateScoreRequest` and a combined `flags` list.
    """
    combined_features: Dict[str, Optional[float]] = {}
    flags: List[str] = []

    for part in (resume_part, match_part, interview_part):
        if part is None:
            continue
        feats = part[0] or {}
        part_notes = part[1] or []
        combined_features.update(feats)
        flags.extend(part_notes)

    request = CandidateScoreRequest(
        candidate_id=candidate_id,
        **combined_features,
    )
    return request, flags
