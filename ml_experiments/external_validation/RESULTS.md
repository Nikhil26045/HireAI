# External Validation Results

## Method & Assumptions
- **Dataset:** 150 test pairs from `C:\datasets\hireai\audit\release\labels\author_labels.csv` (rebuilt 150/150 from `C:\datasets\hireai\resume-job-description-fit` via `clean_text` + MD5 `J`/`R` IDs).
- **Backend Functions:** Imported `parse_resume_text` and `calculate_match_score` directly from `backend/app/services/` without modifying `backend/`. `sqlalchemy` and `app.models.*` were stubbed in `sys.modules`, and `SimpleNamespace(id, requirement_type="skill", requirement_name, importance=3)` was used as a duck-typed stand-in for `JobRequirement`.
- **Job Skill Extraction Assumption:** The backend has no separate job-description skill extractor, so `parse_resume_text` was applied to `job_text` to extract `job_skills` (default `importance=3`, `requirement_type="skill"`).
- **Trivial Baseline:** Plain skill-overlap ratio `|resume_skills ∩ job_skills| / |job_skills|`.

## Results Table ($n = 150$)

| Metric | Backend Matcher | Naive Skill Overlap |
|---|---|---|
| Mean Score — `No Fit` ($n=72$) | `16.11` | `0.1611` |
| Mean Score — `Potential Fit` ($n=36$) | `24.81` | `0.2481` |
| Mean Score — `Good Fit` ($n=42$) | `30.89` | `0.3089` |
| Spearman $\rho$ (95% Bootstrap CI) | `0.1513` (`[-0.0135, 0.3068]`) | `0.1513` (`[-0.0135, 0.3068]`) |
| ROC-AUC, Good vs No Fit (95% Bootstrap CI) | `0.5898` (`[0.4910, 0.6867]`) | `0.5898` (`[0.4910, 0.6867]`) |

### Inter-Annotator Agreement ($n = 40$ shared pairs)
- **Exact Accuracy:** `0.4250`
- **Cohen's $\kappa$ (plain):** `0.1145`
- **Cohen's $\kappa$ (quadratic weighted):** `0.2023`

## 5 Clear Disagreements (IDs, Labels, Scores, Extracted Skills Only)
1. `pair_no=141 | Jc01286f135 | Rff87ab15bc | human=No Fit | backend_score=100.00 | naive_overlap=1.000`
   - `job_skills`: `['c', 'r']`
   - `resume_skills`: `['c', 'java', 'r']`
2. `pair_no=136 | J3fcbe32170 | R9102911b3a | human=No Fit | backend_score=100.00 | naive_overlap=1.000`
   - `job_skills`: `['excel']`
   - `resume_skills`: `['azure', 'business intelligence', 'c', 'c#', 'data analysis', 'data analytics', 'etl', 'excel', 'oracle', 'power bi', 'salesforce', 'sql']`
3. `pair_no=109 | J6076bc81dc | R0e3deb47b5 | human=No Fit | backend_score=100.00 | naive_overlap=1.000`
   - `job_skills`: `['excel']`
   - `resume_skills`: `['excel']`
4. `pair_no=87 | J8ef69c69ba | R68d832f6e4 | human=Good Fit | backend_score=0.00 | naive_overlap=0.000`
   - `job_skills`: `['excel']`
   - `resume_skills`: `[]`
5. `pair_no=145 | J5945b781e7 | Rdc28ccad69 | human=Good Fit | backend_score=0.00 | naive_overlap=0.000`
   - `job_skills`: `[]`
   - `resume_skills`: `['artificial intelligence', 'azure', 'bitbucket', 'c', 'c#', 'c++', 'css', 'git', 'html', 'java', 'javascript', 'machine learning', 'mysql', 'nlp', 'oracle', 'php', 'rest', 'typescript']`

## Honest Conclusion & Implications for BERT Similarity
- **Weak signal, wide uncertainty:** With $n=150$, Spearman $\rho = 0.1513$ (95% CI `[-0.0135, 0.3068]`) crosses `0`, and ROC-AUC $= 0.5898$ (95% CI `[0.4910, 0.6867]`) crosses `0.5`. We cannot claim the current keyword matcher reliably separates `Good Fit` from `No Fit` on this benchmark.
- **Identical to naive overlap:** Under uniform `importance=3` and `requirement_type="skill"`, the backend score is mathematically identical to plain skill-overlap ratio.
- **Why it fails:** Applying `parse_resume_text` to job descriptions often extracts only 1–2 generic skills (e.g., `['excel']`, `['c', 'r']`) or `[]` for non-technical roles, causing false `100.00` or `0.00` scores.
- **Data & label limitations:** $n=150$ is small, labels come primarily from one annotator, and human inter-annotator agreement on the 40 shared pairs is low ($\kappa = 0.1145$, quadratic $\kappa = 0.2023$).
- **Implication for BERT similarity:** Semantic similarity (e.g., BERT/sentence embeddings) is needed to capture role context beyond exact keyword lists, **but** any model evaluated on noisy labels with $\kappa \approx 0.11$–$0.20$ will face a low ceiling—so cleaner, multi-annotator human labels are equally critical.
