# HireAI Candidate Scoring API Contract

**Module:** `ml_experiments/candidate_scoring_prototype/`  
**Owner:** Member 3 – Candidate Scoring Model (Mahima)  
**Router Prefix:** `/api/v1`

> **Authentication Note:** These endpoints currently have **no authentication** built in. JWT / role-based authentication belongs in the main `backend/` FastAPI application when Nikhil mounts this router.

---

## 1. Mounting Instruction for Main Backend

Add this single line to `backend/app/main.py` (or wherever routers are registered):

```python
from ml_experiments.candidate_scoring_prototype.score_api import router as candidate_scoring_router

app.include_router(candidate_scoring_router)
```

---

## 2. Input Validation vs. Internal Scorer Behavior

- **API Layer (`scoring_schema.py`):** Strictly rejects out-of-range values (e.g., `1.5`, `-0.2`), non-numeric strings (`"abc"`), booleans (`true`/`false`), and unknown fields with **`422 Unprocessable Entity`**.
- **Protected Attributes:** `name`, `gender`, `college`, `photo`, and `age` are **accepted** in the request payload, **ignored** during scoring, and **reported** in `flags`.
- **Internal Scorer (`scoring_prototype.py` / `scoring_model.py`):** If called directly in Python, out-of-range values are clamped to `[0.0, 1.0]` rather than raising an exception.

---

## 3. Endpoints

| Method | Path | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/score` | Score a single candidate (`200` even for `INCOMPLETE` status). |
| `POST` | `/api/v1/score/batch` | Score a list of candidates (`{"candidates": [...]}`), max 100 items. |
| `GET` | `/api/v1/score/model-info` | Returns `model_version`, `chosen_model`, `scikit_learn_version`, `feature_order`, and `model_performance`. |
| `GET` | `/api/v1/health` | Health check (`{"status": "ok", "service": "candidate-scoring"}`). |

---

## 4. Field Descriptions (`CandidateScoreResponse`)

| Field | Type | Description |
| :--- | :--- | :--- |
| `candidate_id` | `string` | Unique candidate identifier from the request. |
| `evaluation_status` | `string` | `COMPLETED`, `INTERVIEW_PENDING`, `PARTIAL`, or `INCOMPLETE`. |
| `is_complete` | `boolean` | `true` only when `evaluation_status == "COMPLETED"`. |
| `overall_candidate_score` | `float \| null` | Final 0–100 score (only populated when `COMPLETED`). |
| `pre_interview_score` | `float \| null` | 50% Resume + 50% Job Match score when `INTERVIEW_PENDING`. |
| `category_scores` | `object` | `{ "resume": float\|null, "job_matching": float\|null, "interview": float\|null }`. |
| `feature_contributions` | `object \| null` | Per-feature point contributions + `intercept` (when `ml-ridge` is used). |
| `scoring_engine` | `string` | `"ml-ridge"` or `"rule-based-fallback"`. |
| `model_version` | `string \| null` | Version string of the model or fallback engine. |
| `flags` | `string[]` | Audit messages (fallbacks, contradictions, ignored protected fields). |
| `human_summary` | `string` | Rule-generated neutral summary for recruiters (no hiring/rejection decisions). |

---

## 5. Example Requests & Responses

### A. `COMPLETED`

**Request:**
```json
{
  "candidate_id": "CAND-101",
  "skills_relevance": 0.85,
  "relevant_experience": 0.75,
  "education_relevance": 0.90,
  "required_skills_matched": 0.80,
  "missing_required_skills": 0.20,
  "overall_jd_relevance": 0.82,
  "interview_answer_relevance": 0.78,
  "communication_assessment": 0.85
}
```

**Response (`200 OK`):**
```json
{
  "candidate_id": "CAND-101",
  "evaluation_status": "COMPLETED",
  "is_complete": true,
  "overall_candidate_score": 80.52,
  "pre_interview_score": null,
  "category_scores": {
    "resume": 81.75,
    "job_matching": 80.8,
    "interview": 80.45
  },
  "feature_contributions": {
    "skills_relevance": 13.2862,
    "relevant_experience": 10.9716,
    "education_relevance": 4.5036,
    "required_skills_matched": 10.9342,
    "missing_required_skills": -1.3591,
    "overall_jd_relevance": 11.5567,
    "interview_answer_relevance": 14.8797,
    "communication_assessment": 8.9584,
    "intercept": 6.9021
  },
  "scoring_engine": "ml-ridge",
  "model_version": "v1.0-ml-proxy",
  "flags": [],
  "human_summary": "Strong overall evaluation across resume, job match, and interview."
}
```

### B. `INTERVIEW_PENDING`

**Request:**
```json
{
  "candidate_id": "CAND-102",
  "skills_relevance": 0.85,
  "relevant_experience": 0.75,
  "education_relevance": 0.90,
  "required_skills_matched": 0.80,
  "missing_required_skills": 0.20,
  "overall_jd_relevance": 0.82
}
```

**Response (`200 OK`):**
```json
{
  "candidate_id": "CAND-102",
  "evaluation_status": "INTERVIEW_PENDING",
  "is_complete": false,
  "overall_candidate_score": null,
  "pre_interview_score": 81.28,
  "category_scores": {
    "resume": 81.75,
    "job_matching": 80.8,
    "interview": null
  },
  "feature_contributions": null,
  "scoring_engine": "rule-based-fallback",
  "model_version": "v1.0-pre-interview",
  "flags": [
    "Fallback value used for feature 'interview_answer_relevance' in category 'interview'.",
    "Fallback value used for feature 'communication_assessment' in category 'interview'."
  ],
  "human_summary": "Strong resume and job match; interview pending."
}
```

### C. `PARTIAL`

**Request:**
```json
{
  "candidate_id": "CAND-103",
  "skills_relevance": 0.85,
  "required_skills_matched": 0.80,
  "missing_required_skills": 0.20,
  "overall_jd_relevance": 0.82
}
```

**Response (`200 OK`):**
```json
{
  "candidate_id": "CAND-103",
  "evaluation_status": "PARTIAL",
  "is_complete": false,
  "overall_candidate_score": null,
  "pre_interview_score": null,
  "category_scores": {
    "resume": null,
    "job_matching": 80.8,
    "interview": null
  },
  "feature_contributions": null,
  "scoring_engine": "rule-based-fallback",
  "model_version": null,
  "flags": [
    "Fallback value used for feature 'relevant_experience' in category 'resume'.",
    "Fallback value used for feature 'education_relevance' in category 'resume'.",
    "Fallback value used for feature 'interview_answer_relevance' in category 'interview'.",
    "Fallback value used for feature 'communication_assessment' in category 'interview'."
  ],
  "human_summary": "Partial evaluation data available; awaiting remaining stage inputs."
}
```

### D. `INCOMPLETE`

**Request:**
```json
{
  "candidate_id": "CAND-104"
}
```

**Response (`200 OK`):**
```json
{
  "candidate_id": "CAND-104",
  "evaluation_status": "INCOMPLETE",
  "is_complete": false,
  "overall_candidate_score": null,
  "pre_interview_score": null,
  "category_scores": {
    "resume": null,
    "job_matching": null,
    "interview": null
  },
  "feature_contributions": null,
  "scoring_engine": "rule-based-fallback",
  "model_version": null,
  "flags": [
    "Fallback value used for feature 'skills_relevance' in category 'resume'.",
    "Fallback value used for feature 'relevant_experience' in category 'resume'.",
    "Fallback value used for feature 'education_relevance' in category 'resume'.",
    "Fallback value used for feature 'required_skills_matched' in category 'job_matching'.",
    "Fallback value used for feature 'missing_required_skills' in category 'job_matching'.",
    "Fallback value used for feature 'overall_jd_relevance' in category 'job_matching'.",
    "Fallback value used for feature 'interview_answer_relevance' in category 'interview'.",
    "Fallback value used for feature 'communication_assessment' in category 'interview'."
  ],
  "human_summary": "Insufficient evaluation data to compute an overall score."
}
```
