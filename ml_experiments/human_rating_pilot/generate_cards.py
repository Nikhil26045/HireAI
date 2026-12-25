"""Generate 60 blind candidate cards + answer_key.json outside the repo."""

import json
import random
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple
import pandas as pd

from sanitize import sanitize_resume_dict, sanitize_text

SEED = 42
REPO_PROJECT_DIR = Path(__file__).resolve().parents[2]
JOBS_PATH = REPO_PROJECT_DIR / "ml_experiments" / "job_matching" / "data" / "jobs_raw.parquet"
RESUMES_PATH = REPO_PROJECT_DIR / "ml_experiments" / "job_matching" / "data" / "resumes_raw.parquet"
QUESTIONS_PATH = REPO_PROJECT_DIR / "ML-dataset" / "Interview" / "questions.jsonl"

OUT_DIR = Path("C:/datasets/hireai/human_rating_pilot")
CARDS_PATH = OUT_DIR / "cards.json"
KEY_PATH = OUT_DIR / "answer_key.json"

ENG_JOB_TITLES = {
    "Software Engineer",
    "Backend Engineer",
    "Full Stack Engineer",
    "Data Engineer",
    "ML Engineer",
    "Machine Learning Engineer",
    "DevOps Engineer",
    "Cloud Engineer",
    "Platform Engineer",
    "Site Reliability Engineer",
}

TECH_RESUME_ROLES = {
    "Software Engineer",
    "Backend Engineer",
    "Full Stack Engineer",
    "Frontend Engineer",
    "Data Engineer",
    "ML Engineer",
    "Machine Learning Engineer",
    "DevOps Engineer",
    "Cloud Engineer",
    "QA Engineer",
}

ROLE_DOMAIN_MAP = {
    "Backend Engineer": ["python-engineering", "model-serving", "debugging", "mlops", "data-pipelines"],
    "Full Stack Engineer": ["python-engineering", "debugging", "model-serving", "evaluation-observability"],
    "Software Engineer": ["python-engineering", "debugging", "ml-system-design", "evaluation-observability"],
    "Data Engineer": ["data-pipelines", "python-engineering", "mlops", "evaluation-observability"],
    "ML Engineer": ["mlops", "model-serving", "ml-system-design", "llm-rag", "evaluation-observability"],
    "Machine Learning Engineer": ["mlops", "model-serving", "ml-system-design", "llm-rag", "evaluation-observability"],
}


def _to_list(val: Any) -> List[str]:
    if val is None:
        return []
    if isinstance(val, (list, tuple)):
        return [str(x) for x in val]
    if hasattr(val, "tolist"):
        return [str(x) for x in val.tolist()]
    return [str(val)]


def skill_overlap_ratio(job_skills: List[str], resume_skills: List[str]) -> float:
    j_set = {s.lower().strip() for s in job_skills if str(s).strip()}
    r_set = {s.lower().strip() for s in resume_skills if str(s).strip()}
    if not j_set:
        return 0.0
    return len(j_set & r_set) / len(j_set)


def build_candidate_answer(question: Dict[str, Any], level: str, rng: random.Random) -> str:
    """Build a natural-sounding candidate answer by rules (no copy-pasting full reference)."""
    concepts = _to_list(question.get("expected_concepts", []))
    ref_sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", str(question.get("reference_answer", ""))) if s.strip()]

    if level == "excellent":
        picked_sents = ref_sents[:2] if len(ref_sents) >= 2 else ref_sents
        concept_str = ", ".join(concepts)
        return (
            f"In my experience, {' '.join(picked_sents)} "
            f"To make this concrete, I always account for {concept_str} when designing or operating this in production."
        )
    if level == "good":
        k = max(1, round(len(concepts) * 2 / 3))
        chosen = concepts[:k]
        first_sent = ref_sents[0] if ref_sents else ""
        return (
            f"Usually I approach this by focusing on {', '.join(chosen)}. "
            f"{first_sent}"
        )
    if level == "weak":
        k = max(1, len(concepts) // 3)
        chosen = concepts[:k]
        return (
            f"I think it mostly comes down to {chosen[0] if chosen else 'the basics'}, "
            f"though I haven't had to tune all the edge cases in depth."
        )
    if level == "poor":
        poor_templates = [
            "I usually just keep things simple and follow whatever default setup the team already has.",
            "I'm not completely sure about the details here, I would probably look it up or ask a senior.",
            "That depends on the project, I haven't worked directly with that part yet.",
        ]
        return rng.choice(poor_templates)
    raise ValueError(f"Unknown level: {level}")


def select_questions_for_job(job_title: str, questions: List[Dict[str, Any]], rng: random.Random) -> List[Dict[str, Any]]:
    preferred_domains = ROLE_DOMAIN_MAP.get(job_title, ["python-engineering", "debugging", "mlops"])
    pool = [q for q in questions if q.get("domain") in preferred_domains]
    if len(pool) < 3:
        pool = questions
    return rng.sample(pool, 3)


def generate(seed: int = SEED) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    rng = random.Random(seed)
    jobs_df = pd.read_parquet(JOBS_PATH)
    resumes_df = pd.read_parquet(RESUMES_PATH)
    with open(QUESTIONS_PATH, encoding="utf-8") as f:
        questions = [json.loads(line) for line in f if line.strip()]

    eng_jobs = jobs_df[jobs_df["job_title"].isin(ENG_JOB_TITLES)].copy().reset_index(drop=True)
    tech_resumes = resumes_df[resumes_df["role"].isin(TECH_RESUME_ROLES)].copy().reset_index(drop=True)
    print(f"Qualifying engineering jobs: {len(eng_jobs)} | Tech resumes: {len(tech_resumes)}")

    # Shuffle both pools and build candidate pairs by band without repeating jobs or resumes
    job_rows = eng_jobs.sample(frac=1.0, random_state=seed).to_dict("records")
    res_rows = tech_resumes.sample(frac=1.0, random_state=seed).to_dict("records")

    bands: Dict[str, List[Tuple[Dict[str, Any], Dict[str, Any], float]]] = {"high": [], "medium": [], "low": []}
    used_jobs = set()
    used_resumes = set()

    # Count available pairs on a 300-job x 300-resume sample for reporting
    for j in job_rows:
        if len(bands["high"]) >= 20 and len(bands["medium"]) >= 20 and len(bands["low"]) >= 20:
            break
        if j["job_id"] in used_jobs:
            continue
        j_skills = _to_list(j["must_have_skills"])
        for r in res_rows:
            if r["resume_id"] in used_resumes:
                continue
            ov = skill_overlap_ratio(j_skills, _to_list(r["skills"]))
            band = "high" if ov >= 0.67 else ("medium" if ov >= 0.33 else "low")
            if len(bands[band]) < 20:
                bands[band].append((j, r, ov))
                used_jobs.add(j["job_id"])
                used_resumes.add(r["resume_id"])
                break

    print(f"Sampled pairs: high={len(bands['high'])}, medium={len(bands['medium'])}, low={len(bands['low'])}")
    all_pairs = [(b, j, r, ov) for b, lst in bands.items() for (j, r, ov) in lst]
    rng.shuffle(all_pairs)

    level_patterns = [
        ["excellent", "excellent", "good"],
        ["good", "good", "excellent"],
        ["good", "weak", "good"],
        ["weak", "poor", "weak"],
        ["poor", "weak", "poor"],
        ["excellent", "weak", "poor"],
    ]

    cards: List[Dict[str, Any]] = []
    answer_key: List[Dict[str, Any]] = []

    for idx, (band, j, r, ov) in enumerate(all_pairs, start=1):
        card_id = f"CARD_{idx:03d}"
        qs = select_questions_for_job(j["job_title"], questions, rng)
        levels = level_patterns[(idx - 1) % len(level_patterns)]
        rng.shuffle(levels)

        qa_items = []
        for q, lvl in zip(qs, levels):
            qa_items.append({
                "question_id": q["id"],
                "domain": q["domain"],
                "question": q["question"],
                "candidate_answer": build_candidate_answer(q, lvl, rng),
            })

        sanitized_resume = sanitize_resume_dict({
            "role": r["role"],
            "seniority": r["seniority"],
            "years_experience": int(r["years_experience"]),
            "industry": r["industry"],
            "education": r["education"],
            "skills": _to_list(r["skills"]),
            "summary": r["summary"],
            "experience_bullets": _to_list(r["experience_bullets"]),
        })

        cards.append({
            "card_id": card_id,
            "job": {
                "job_title": j["job_title"],
                "seniority": j["seniority"],
                "industry": j["industry"],
                "must_have_skills": _to_list(j["must_have_skills"]),
                "nice_to_have_skills": _to_list(j["nice_to_have_skills"]),
                "description": sanitize_text(j["description"]),
                "responsibilities": [sanitize_text(x) for x in _to_list(j["responsibilities"])],
                "requirements": [sanitize_text(x) for x in _to_list(j["requirements"])],
            },
            "resume": sanitized_resume,
            "interview": qa_items,
        })

        answer_key.append({
            "card_id": card_id,
            "job_id": j["job_id"],
            "resume_id": r["resume_id"],
            "overlap_band": band,
            "overlap_ratio": round(ov, 4),
            "answer_levels": levels,
        })

    return cards, answer_key


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cards, answer_key = generate(SEED)
    with open(CARDS_PATH, "w", encoding="utf-8") as f:
        json.dump(cards, f, indent=2)
    with open(KEY_PATH, "w", encoding="utf-8") as f:
        json.dump(answer_key, f, indent=2)
    print(f"Wrote {len(cards)} cards to {CARDS_PATH}")
    print(f"Wrote {len(answer_key)} keys to {KEY_PATH}")


if __name__ == "__main__":
    main()
