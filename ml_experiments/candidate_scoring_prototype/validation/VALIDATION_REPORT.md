# Candidate Scoring End-to-End Validation Report

## 1. Method
We validated the full candidate scoring pipeline (`feature_adapter.py` -> `build_score_request` -> `score_candidate_payload`) using 21 synthetic candidates in real backend data shapes (`parsed_data`, `calculate_match_score` output, and `calculate_evaluation` list) for a single sample job.

Expected statuses and the intended ranking of the 12 `strong`/`average`/`weak` candidates were decided **before** running the pipeline, based on the rules in `feature_adapter.py` and `scoring_prototype.py`.

## 2. Sample Job
- **Title**: Python Backend Developer
- **Minimum Experience**: 1 year
- **Education Requirement**: Bachelor's
- **Requirements (8 total, total importance weight = 28)**:
  - `Python` (skill, importance 5)
  - `FastAPI` (skill, importance 5)
  - `SQL` (skill, importance 4)
  - `Docker` (skill, importance 3)
  - `Git` (skill, importance 2)
  - `Unit Testing` (skill, importance 3)
  - `1+ years backend` (experience, importance 4)
  - `Bachelor's degree` (education, importance 2)

## 3. Results Table

| Candidate | Group | Expected Status | Actual Status | Overall | Pre-Interview | Resume | Job Match | Interview | Engine |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `strong_1` | strong | COMPLETED | COMPLETED | 97.59 | — | 100.00 | 100.00 | 93.41 | ml-ridge |
| `strong_2` | strong | COMPLETED | COMPLETED | 92.44 | — | 95.91 | 94.29 | 87.53 | ml-ridge |
| `strong_3` | strong | COMPLETED | COMPLETED | 84.25 | — | 87.73 | 82.86 | 82.87 | ml-ridge |
| `strong_4` | strong | COMPLETED | COMPLETED | 79.79 | — | 83.64 | 77.14 | 79.30 | ml-ridge |
| `avg_1` | average | COMPLETED | COMPLETED | 70.03 | — | 77.50 | 63.57 | 69.30 | ml-ridge |
| `avg_2` | average | COMPLETED | COMPLETED | 64.85 | — | 75.45 | 55.71 | 63.30 | ml-ridge |
| `avg_3` | average | COMPLETED | COMPLETED | 45.20 | — | 49.32 | 30.71 | 58.00 | ml-ridge |
| `avg_4` | average | COMPLETED | COMPLETED | 38.28 | — | 42.27 | 22.14 | 52.70 | ml-ridge |
| `weak_1` | weak | COMPLETED | COMPLETED | 19.60 | — | 14.09 | 5.71 | 43.05 | ml-ridge |
| `weak_2` | weak | COMPLETED | COMPLETED | 12.46 | — | 5.00 | 0.00 | 36.05 | ml-ridge |
| `weak_3` | weak | COMPLETED | COMPLETED | 9.71 | — | 5.00 | 0.00 | 26.75 | ml-ridge |
| `weak_4` | weak | COMPLETED | COMPLETED | 6.74 | — | 5.00 | 0.00 | 16.75 | ml-ridge |
| `fresher_1` | fresher | COMPLETED | COMPLETED | 74.49 | — | 60.00 | 83.57 | 83.95 | ml-ridge |
| `fresher_2` | fresher | COMPLETED | COMPLETED | 58.31 | — | 43.64 | 60.71 | 75.30 | ml-ridge |
| `no_interview_1` | no_interview | INTERVIEW_PENDING | INTERVIEW_PENDING | — | 87.74 | 89.77 | 85.71 | — | rule-based-fallback |
| `no_interview_2` | no_interview | INTERVIEW_PENDING | INTERVIEW_PENDING | — | 65.63 | 73.41 | 57.86 | — | rule-based-fallback |
| `partial_interview_1` | partial_interview | INTERVIEW_PENDING | INTERVIEW_PENDING | — | 80.39 | 83.64 | 77.14 | — | rule-based-fallback |
| `empty_resume_1` | empty_resume | PARTIAL | PARTIAL | — | — | — | 35.71 | 70.70 | rule-based-fallback |
| `garbage_1` | garbage | PARTIAL | PARTIAL | — | — | — | 90.00 | 81.25 | rule-based-fallback |
| `fairness_a` | fairness_pair | COMPLETED | COMPLETED | 85.49 | — | 89.77 | 85.71 | 81.30 | ml-ridge |
| `fairness_b` | fairness_pair | COMPLETED | COMPLETED | 85.49 | — | 89.77 | 85.71 | 81.30 | ml-ridge |

## 4. Findings

| Check | Result | Details |
| :--- | :---: | :--- |
| a. All candidates return response | **PASS** | All 21 candidates returned a valid `CandidateScoreResponse` without crashing. |
| b. Statuses match `expected_status` | **PASS** | All 21 statuses matched the pre-run expectations. |
| c. Group means & Spearman rank | **PASS** | Strong > Average > Weak; Spearman rank correlation = **1.0000**. |
| d. Fairness pair identical & flagged | **PASS** | Scores are identical (`85.49`), and `name`, `gender`, `college` are all flagged (fixed). |
| e. Incomplete candidates no final score | **PASS** | `no_interview_1/2`, `partial_interview_1`, `empty_resume_1`, `garbage_1` all have `overall_candidate_score=None`. |
| f. Garbage input clamped/flagged | **PASS** | Out-of-range values clamped to `[0.0, 1.0]`, invalid types skipped/flagged, no crash. |
| g. Freshers not marked incomplete | **PASS** | `fresher_1` (`74.49`) and `fresher_2` (`58.31`) both received `COMPLETED` status. |
| h. ML vs rule-based tolerance | **PASS** | Max `|ML - Rule|` difference = **0.9400** (within `5.0` tolerance). |
| i. Deterministic scoring | **PASS** | Scoring the same candidate twice produced identical results. |

### Key Bugs & Observations
1. **Protected attribute flagging bug (`test_d_fairness_pair_identical_and_flagged` — fixed)**:
   - Validation found that `"name"` was not treated as protected in `scoring_model.py` (`PROTECTED_ATTRIBUTES`) and that unsent (`None`) fields like `photo` and `age` were flagged.
   - Fixed in `scoring_model.py` by adding `"name"` to `PROTECTED_ATTRIBUTES` and only flagging protected fields whose value is not `None` (deduplicated case-insensitively), with regression tests added in `test_scoring_model.py`.
2. **`build_score_request` does not accept demographic fields**:
   - `build_score_request()` in `feature_adapter.py` only accepts `candidate_id`, `resume_part`, `match_part`, and `interview_part`, so callers cannot pass `name`, `gender`, or `college` through `build_score_request` directly without modifying the returned `CandidateScoreRequest`.

## 5. Limitations
- **Synthetic proxy labels**: The Ridge regression model (`scoring_model.py`) is trained on synthetic proxy labels, not real hiring outcomes. This validation checks sensible, consistent behavior—not hiring accuracy.
- **Hand-made sample**: The 21 candidates were hand-crafted to cover specific edge cases and groups, not sampled from real applicants.
- **No real hiring outcomes**: There is no ground-truth job performance or recruiter decision data to validate against.
- **Cross-job comparability**: Scores are not directly comparable across jobs with different numbers or weights of requirements.
- **Policy-driven rules**: Rules such as treating 0 years of experience as valid (`0.0`) for freshers and treating missing job requirements as satisfied (`1.0`) are chosen engineering policies, not learned values.
