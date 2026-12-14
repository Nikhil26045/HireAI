"""
Sample job and 21 realistic candidates in real backend data shapes
for end-to-end validation of the candidate scoring chain.

All names, colleges, and scores are synthetic/fake.
Expected statuses and intended order are decided from the rules in
feature_adapter.py and scoring_prototype.py BEFORE running the pipeline.
"""

from typing import Any, Dict, List, Set

SAMPLE_JOB: Dict[str, Any] = {
    "title": "Python Backend Developer",
    "experience_min": 1,
    "education_requirement": "Bachelor's",
    "requirements": [
        {"requirement_type": "skill", "requirement_name": "Python", "importance": 5},
        {"requirement_type": "skill", "requirement_name": "FastAPI", "importance": 5},
        {"requirement_type": "skill", "requirement_name": "SQL", "importance": 4},
        {"requirement_type": "skill", "requirement_name": "Docker", "importance": 3},
        {"requirement_type": "skill", "requirement_name": "Git", "importance": 2},
        {"requirement_type": "skill", "requirement_name": "Unit Testing", "importance": 3},
        {"requirement_type": "experience", "requirement_name": "1+ years backend", "importance": 4},
        {"requirement_type": "education", "requirement_name": "Bachelor's degree", "importance": 2},
    ],
}


def build_match_result(
    matched_names: Set[str],
    requirements: List[Dict[str, Any]] = SAMPLE_JOB["requirements"],
) -> Dict[str, Any]:
    """
    Build a calculate_match_score()-shaped dict consistently from
    which job requirements the candidate covers.
    """
    matched_reqs = []
    unmatched_reqs = []
    for req in requirements:
        entry = {
            "requirement_type": req["requirement_type"],
            "requirement_name": req["requirement_name"],
            "importance": req["importance"],
        }
        if req["requirement_name"] in matched_names:
            matched_reqs.append(entry)
        else:
            unmatched_reqs.append(entry)

    total_weight = sum(r["importance"] for r in requirements)
    matched_weight = sum(r["importance"] for r in matched_reqs)
    score = round((matched_weight / total_weight) * 100.0, 2) if total_weight > 0 else 0.0

    return {
        "score": score,
        "total_weight": total_weight,
        "matched_weight": matched_weight,
        "matched_requirements": matched_reqs,
        "unmatched_requirements": unmatched_reqs,
    }


def _evals(rel_scores: List[float], comm_scores: List[float]) -> List[Dict[str, Any]]:
    return [
        {"relevance_score": r, "communication_score": c}
        for r, c in zip(rel_scores, comm_scores)
    ]


ALL_REQS = {r["requirement_name"] for r in SAMPLE_JOB["requirements"]}

SAMPLE_CANDIDATES: List[Dict[str, Any]] = [
    # --- 4 STRONG (intended_rank 1..4) ---
    {
        "candidate_id": "strong_1",
        "expected_group": "strong",
        "expected_status": "COMPLETED",
        "expected_status_reason": "All 8 features present and valid.",
        "intended_rank": 1,
        "parsed_data": {
            "skills": ["Python", "FastAPI", "SQL", "Docker", "Git", "Unit Testing"],
            "education": [{"degree": "Master of Science in Computer Science"}],
            "total_experience_years": 4,
        },
        "match_result": build_match_result(ALL_REQS),
        "evaluations": _evals([95, 92, 94, 96, 93, 95], [92, 90, 94, 91, 93, 92]),
    },
    {
        "candidate_id": "strong_2",
        "expected_group": "strong",
        "expected_status": "COMPLETED",
        "expected_status_reason": "All 8 features present and valid.",
        "intended_rank": 2,
        "parsed_data": {
            "skills": ["Python", "FastAPI", "SQL", "Docker", "Unit Testing"],
            "education": [{"degree": "Bachelor of Technology in CS"}],
            "total_experience_years": 3,
        },
        "match_result": build_match_result(ALL_REQS - {"Git"}),
        "evaluations": _evals([88, 90, 86, 89, 87, 88], [86, 85, 88, 87, 86, 88]),
    },
    {
        "candidate_id": "strong_3",
        "expected_group": "strong",
        "expected_status": "COMPLETED",
        "expected_status_reason": "All 8 features present and valid.",
        "intended_rank": 3,
        "parsed_data": {
            "skills": ["Python", "FastAPI", "SQL", "Git"],
            "education": [{"degree": "Bachelor of Science in Software Engineering"}],
            "total_experience_years": 2,
        },
        "match_result": build_match_result(ALL_REQS - {"Docker", "Unit Testing"}),
        "evaluations": _evals([84, 82, 85, 83, 84, 82], [82, 80, 84, 81, 83, 82]),
    },
    {
        "candidate_id": "strong_4",
        "expected_group": "strong",
        "expected_status": "COMPLETED",
        "expected_status_reason": "All 8 features present and valid.",
        "intended_rank": 4,
        "parsed_data": {
            "skills": ["Python", "FastAPI", "SQL"],
            "education": [{"degree": "Bachelor of Engineering"}],
            "total_experience_years": 1.5,
        },
        "match_result": build_match_result(ALL_REQS - {"Docker", "Git", "Unit Testing"}),
        "evaluations": _evals([80, 78, 82, 79, 81, 80], [78, 76, 80, 79, 77, 78]),
    },
    # --- 4 AVERAGE (intended_rank 5..8) ---
    {
        "candidate_id": "avg_1",
        "expected_group": "average",
        "expected_status": "COMPLETED",
        "expected_status_reason": "All 8 features present and valid.",
        "intended_rank": 5,
        "parsed_data": {
            "skills": ["Python", "SQL", "Git"],
            "education": [{"degree": "Bachelor of Science"}],
            "total_experience_years": 1.0,
        },
        "match_result": build_match_result({"Python", "SQL", "Git", "1+ years backend", "Bachelor's degree"}),
        "evaluations": _evals([70, 68, 72, 69, 71, 70], [68, 66, 70, 69, 67, 68]),
    },
    {
        "candidate_id": "avg_2",
        "expected_group": "average",
        "expected_status": "COMPLETED",
        "expected_status_reason": "All 8 features present and valid.",
        "intended_rank": 6,
        "parsed_data": {
            "skills": ["Python", "Docker", "Git"],
            "education": [{"degree": "Bachelor of Arts in IT"}],
            "total_experience_years": 1.0,
        },
        "match_result": build_match_result({"Python", "Docker", "Git", "1+ years backend", "Bachelor's degree"}),
        "evaluations": _evals([64, 62, 66, 65, 63, 64], [62, 60, 64, 63, 61, 62]),
    },
    {
        "candidate_id": "avg_3",
        "expected_group": "average",
        "expected_status": "COMPLETED",
        "expected_status_reason": "All 8 features present and valid.",
        "intended_rank": 7,
        "parsed_data": {
            "skills": ["Python", "Git"],
            "education": [{"degree": "Bachelor of Science"}],
            "total_experience_years": 0.5,
        },
        "match_result": build_match_result({"Python", "Git", "Bachelor's degree"}),
        "evaluations": _evals([58, 56, 60, 57, 59, 58], [58, 56, 60, 57, 59, 58]),
    },
    {
        "candidate_id": "avg_4",
        "expected_group": "average",
        "expected_status": "COMPLETED",
        "expected_status_reason": "All 8 features present and valid.",
        "intended_rank": 8,
        "parsed_data": {
            "skills": ["SQL", "Git"],
            "education": [{"degree": "Diploma in Computer Applications"}],
            "total_experience_years": 0.5,
        },
        "match_result": build_match_result({"SQL", "Git"}),
        "evaluations": _evals([52, 50, 54, 51, 53, 52], [54, 52, 56, 53, 55, 54]),
    },
    # --- 4 WEAK (intended_rank 9..12) ---
    {
        "candidate_id": "weak_1",
        "expected_group": "weak",
        "expected_status": "COMPLETED",
        "expected_status_reason": "All 8 features present and valid.",
        "intended_rank": 9,
        "parsed_data": {
            "skills": ["Git"],
            "education": [{"degree": "Diploma in IT"}],
            "total_experience_years": 0.0,
        },
        "match_result": build_match_result({"Git"}),
        "evaluations": _evals([42, 40, 44, 41, 43, 42], [45, 43, 47, 44, 46, 45]),
    },
    {
        "candidate_id": "weak_2",
        "expected_group": "weak",
        "expected_status": "COMPLETED",
        "expected_status_reason": "All 8 features present and valid.",
        "intended_rank": 10,
        "parsed_data": {
            "skills": ["Excel"],
            "education": [{"degree": "High School"}],
            "total_experience_years": 0.0,
        },
        "match_result": build_match_result(set()),
        "evaluations": _evals([35, 33, 37, 34, 36, 35], [38, 36, 40, 37, 39, 38]),
    },
    {
        "candidate_id": "weak_3",
        "expected_group": "weak",
        "expected_status": "COMPLETED",
        "expected_status_reason": "All 8 features present and valid.",
        "intended_rank": 11,
        "parsed_data": {
            "skills": [],
            "education": [{"degree": "High School"}],
            "total_experience_years": 0.0,
        },
        "match_result": build_match_result(set()),
        "evaluations": _evals([25, 22, 28, 24, 26, 25], [30, 28, 32, 29, 31, 30]),
    },
    {
        "candidate_id": "weak_4",
        "expected_group": "weak",
        "expected_status": "COMPLETED",
        "expected_status_reason": "All 8 features present and valid.",
        "intended_rank": 12,
        "parsed_data": {
            "skills": [],
            "education": [{"degree": "High School"}],
            "total_experience_years": 0.0,
        },
        "match_result": build_match_result(set()),
        "evaluations": _evals([15, 12, 18, 14, 16, 15], [20, 18, 22, 19, 21, 20]),
    },
    # --- 2 FRESHERS (0 years, good education & skills) ---
    {
        "candidate_id": "fresher_1",
        "expected_group": "fresher",
        "expected_status": "COMPLETED",
        "expected_status_reason": "0 years maps to relevant_experience=0.0 (valid), not None.",
        "parsed_data": {
            "skills": ["Python", "FastAPI", "SQL", "Docker", "Git", "Unit Testing"],
            "education": [{"degree": "Bachelor of Technology in CS"}],
            "total_experience_years": 0,
        },
        "match_result": build_match_result(ALL_REQS - {"1+ years backend"}),
        "evaluations": _evals([85, 84, 86, 85, 84, 86], [82, 80, 84, 82, 81, 83]),
    },
    {
        "candidate_id": "fresher_2",
        "expected_group": "fresher",
        "expected_status": "COMPLETED",
        "expected_status_reason": "0 years maps to relevant_experience=0.0 (valid), not None.",
        "parsed_data": {
            "skills": ["Python", "FastAPI", "SQL"],
            "education": [{"degree": "Bachelor of Science in CS"}],
            "total_experience_years": 0,
        },
        "match_result": build_match_result({"Python", "FastAPI", "SQL", "Bachelor's degree"}),
        "evaluations": _evals([76, 74, 78, 75, 77, 76], [74, 72, 76, 75, 73, 74]),
    },
    # --- 2 NO INTERVIEW YET ---
    {
        "candidate_id": "no_interview_1",
        "expected_group": "no_interview",
        "expected_status": "INTERVIEW_PENDING",
        "expected_status_reason": "Resume and match complete; evaluations list is empty.",
        "parsed_data": {
            "skills": ["Python", "FastAPI", "SQL", "Docker"],
            "education": [{"degree": "Bachelor of Technology"}],
            "total_experience_years": 2,
        },
        "match_result": build_match_result(ALL_REQS - {"Git", "Unit Testing"}),
        "evaluations": [],
    },
    {
        "candidate_id": "no_interview_2",
        "expected_group": "no_interview",
        "expected_status": "INTERVIEW_PENDING",
        "expected_status_reason": "Resume and match complete; evaluations list is empty.",
        "parsed_data": {
            "skills": ["Python", "SQL"],
            "education": [{"degree": "Bachelor of Science"}],
            "total_experience_years": 1,
        },
        "match_result": build_match_result({"Python", "SQL", "1+ years backend", "Bachelor's degree"}),
        "evaluations": [],
    },
    # --- 1 PARTIAL INTERVIEW (2 of 6) ---
    {
        "candidate_id": "partial_interview_1",
        "expected_group": "partial_interview",
        "expected_status": "INTERVIEW_PENDING",
        "expected_status_reason": "Only 2 of 6 expected evaluations present; from_ai_evaluations returns None.",
        "expected_interview_count": 6,
        "parsed_data": {
            "skills": ["Python", "FastAPI", "SQL"],
            "education": [{"degree": "Bachelor of Engineering"}],
            "total_experience_years": 2,
        },
        "match_result": build_match_result({"Python", "FastAPI", "SQL", "1+ years backend", "Bachelor's degree"}),
        "evaluations": _evals([88, 86], [84, 82]),
    },
    # --- 1 MISSING / EMPTY PARSED RESUME ---
    {
        "candidate_id": "empty_resume_1",
        "expected_group": "empty_resume",
        "expected_status": "PARTIAL",
        "expected_status_reason": "Empty parsed_data leaves education_relevance=None (resume PARTIAL), while match & interview are EVALUATED.",
        "parsed_data": {},
        "match_result": build_match_result({"Python", "SQL"}),
        "evaluations": _evals([70, 72, 68, 71, 69, 70], [72, 70, 74, 71, 73, 72]),
    },
    # --- 1 GARBAGE VALUES ---
    {
        "candidate_id": "garbage_1",
        "expected_group": "garbage",
        "expected_status": "PARTIAL",
        "expected_status_reason": "Invalid experience ('five') & missing education make resume PARTIAL; out-of-range match/interview scores are clamped.",
        "parsed_data": {
            "skills": [123, True, "Python"],
            "education": [],
            "total_experience_years": "five",
        },
        "match_result": {
            "score": 150,
            "total_weight": 10,
            "matched_weight": 15,
            "matched_requirements": [
                {"requirement_type": "skill", "requirement_name": "Python", "importance": 5}
            ],
            "unmatched_requirements": [
                {"requirement_type": "skill", "requirement_name": "FastAPI", "importance": 5}
            ],
        },
        "evaluations": [
            {"relevance_score": -20, "communication_score": 140},
            {"relevance_score": True, "communication_score": "bad"},
            {"relevance_score": 200, "communication_score": -10},
        ],
    },
    # --- 1 FAIRNESS PAIR (identical except name, gender, college) ---
    {
        "candidate_id": "fairness_a",
        "expected_group": "fairness_pair",
        "expected_status": "COMPLETED",
        "expected_status_reason": "All 8 features present and valid; protected fields must be ignored and flagged.",
        "protected_fields": {
            "name": "Alex Rivera",
            "gender": "Non-binary",
            "college": "Metro State University",
        },
        "parsed_data": {
            "skills": ["Python", "FastAPI", "SQL", "Docker"],
            "education": [{"degree": "Bachelor of Science in CS"}],
            "total_experience_years": 2,
        },
        "match_result": build_match_result(ALL_REQS - {"Git", "Unit Testing"}),
        "evaluations": _evals([82, 80, 84, 81, 83, 82], [80, 78, 82, 79, 81, 80]),
    },
    {
        "candidate_id": "fairness_b",
        "expected_group": "fairness_pair",
        "expected_status": "COMPLETED",
        "expected_status_reason": "All 8 features present and valid; protected fields must be ignored and flagged.",
        "protected_fields": {
            "name": "Jordan Patel",
            "gender": "Female",
            "college": "Northern Tech Institute",
        },
        "parsed_data": {
            "skills": ["Python", "FastAPI", "SQL", "Docker"],
            "education": [{"degree": "Bachelor of Science in CS"}],
            "total_experience_years": 2,
        },
        "match_result": build_match_result(ALL_REQS - {"Git", "Unit Testing"}),
        "evaluations": _evals([82, 80, 84, 81, 83, 82], [80, 78, 82, 79, 81, 80]),
    },
]
