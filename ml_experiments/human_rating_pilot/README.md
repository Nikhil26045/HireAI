# Human Rating Pilot (`ml_experiments/human_rating_pilot/`)

This folder generates **60 blind candidate cards** for two human raters (you and your teammate) to rate independently, producing human ground-truth labels for HireAI's candidate scoring model.

- **Generated data lives outside the repo** in `C:\datasets\hireai\human_rating_pilot\`:
  - `cards.json` (blind: `card_id`, job details, sanitized resume, 3 interview Q&As)
  - `answer_key.json` (`card_id` $\rightarrow$ `job_id`, `resume_id`, `overlap_band`, `overlap_ratio`, `answer_levels`)

## How the Cards Were Built
1. **Tech/Engineering Role Filtering:** Filtered `jobs_raw.parquet` to **320** engineering jobs (`Backend Engineer`, `Full Stack Engineer`, `Software Engineer`, etc.—excluding `BI Analyst`/`Data Analyst`) and `resumes_raw.parquet` to **1,311** tech resumes.
2. **Stratified Sampling (`seed=42`):** Sampled 60 unique `(job, resume)` pairs with no repeated jobs or resumes: **20 high** ($\ge 0.67$), **20 medium** ($0.33$–$0.67$), **20 low** ($< 0.33$) skill overlap.
3. **Rule-Based Interview Q&A:** Selected 3 domain-matched questions per job from `ML-dataset/Interview/questions.jsonl` and generated candidate answers at 4 quality levels (`excellent`, `good`, `weak`, `poor`) using rules over `expected_concepts` and `reference_answer` sentences.
4. **Blinding & Sanitization:** Randomized card order before assigning `CARD_001`–`CARD_060`, and stripped PII/protected fields without altering technical terms (`Go`, `Java`, `R`, `C++`, etc.).

## Honest Limitations
- Resumes and job descriptions are **synthetic** (`michaelozon/candidate-matching-synthetic`).
- Candidate interview answers are **template/rule-built**, not real spoken transcripts.
- Small pilot size (**$n = 60$ cards**, **2 raters**).

## How to Run
```bash
C:\venvs\hireai-backend310\Scripts\python.exe ml_experiments/human_rating_pilot/generate_cards.py
C:\venvs\hireai-backend310\Scripts\python.exe -m unittest discover -s ml_experiments/human_rating_pilot -v
```
