# BERT Semantic Similarity External Validation (`RESULTS_BERT.md`)

## 1. Methods (Fixed Settings, No Tuning)
All 5 methods were evaluated on the exact same **150 human-labeled pairs** (`No Fit`: 72, `Potential Fit`: 36, `Good Fit`: 42) from `C:\datasets\hireai\audit\release\labels\author_labels.csv` and `C:\datasets\hireai\resume-job-description-fit`.

| ID | Method | Fixed Settings & Truncation Behaviour |
|---|---|---|
| **A** | Backend Skill Overlap (Baseline) | `parse_resume_text` on resume & job text, `calculate_match_score` (`importance=3`, `type="skill"`). |
| **B** | `all-MiniLM-L6-v2` (Full Text) | Cosine similarity of full-text embeddings. `max_seq_length = 256`; **avg tokens lost:** `354.0` (job), `886.9` (resume). |
| **C** | `all-MiniLM-L6-v2` (Chunked) | `200`-word chunks, `40`-word overlap (`stride=160`). Score = mean of max cosine similarity per job chunk. **Avg chunk token length:** `278.3` (slightly above 256). |
| **D** | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Cross-encoder on `(job, resume)` pairs, `max_length = 512`. HuggingFace `longest_first` truncation cuts the longer sequence from the end. |
| **E** | Exploratory `RankAvg(A, C)` | Average of normalized ranks of **A** and **C** (clearly exploratory). |

---

## 2. Results Table ($n = 150$)

| Method | Mean `No Fit` | Mean `Potential Fit` | Mean `Good Fit` | Spearman $\rho$ (95% CI) | ROC-AUC Good vs No (95% CI) |
|---|---|---|---|---|---|
| **A. Baseline (Skill Overlap)** | `16.109` | `24.815` | `30.892` | `+0.1513` (`[-0.0135, +0.3068]`) | `0.5898` (`[0.4910, 0.6867]`) |
| **B. MiniLM Full-Text** | `0.374` | `0.429` | `0.471` | `+0.3481` (`[+0.2066, +0.4920]`) | `0.7292` (`[0.6326, 0.8196]`) |
| **C. MiniLM Chunked (200/40)** | `0.387` | `0.415` | `0.468` | `+0.2946` (`[+0.1341, +0.4344]`) | `0.7093` (`[0.6116, 0.8062]`) |
| **D. Cross-Encoder (512)** | `-7.522` | `-7.430` | `-7.256` | `+0.0896` (`[-0.0673, +0.2410]`) | `0.5671` (`[0.4630, 0.6702]`) |
| **E. Exploratory RankAvg(A, C)** | `0.448` | `0.502` | `0.598` | `+0.3276` (`[+0.1833, +0.4795]`) | `0.7254` (`[0.6237, 0.8111]`) |

### Paired Bootstrap Spearman Difference vs Baseline A
| Method | $\Delta\rho = \rho_{\text{method}} - \rho_A$ | 95% Bootstrap CI |
|---|---|---|
| **B. MiniLM Full-Text** | `+0.1968` | `[-0.0188, +0.4185]` |
| **C. MiniLM Chunked (200/40)** | `+0.1432` | `[-0.0866, +0.3716]` |
| **D. Cross-Encoder (512)** | `-0.0618` | `[-0.2946, +0.1765]` |

---

## 3. Plain-English Reading (for Viva)
- **Bi-encoder (`all-MiniLM-L6-v2`) vs Keyword Overlap:** Both MiniLM Full-Text ($\rho = +0.35$, AUC $= 0.73$) and MiniLM Chunked ($\rho = +0.29$, AUC $= 0.71$) have 95% CIs strictly above `0` (for $\rho$) and `0.5` (for AUC), whereas keyword overlap's CIs cross both thresholds. However, the **paired bootstrap difference** CIs (`[-0.0188, +0.4185]` for B; `[-0.0866, +0.3716]` for C) still slightly cross `0`, so with $n=150$ we see a **promising trend** rather than statistically definitive proof of superiority over A.
- **Why Cross-Encoder (D) failed:** `ms-marco-MiniLM-L-6-v2` was trained on short web search queries vs passages, not long resumes/JDs, and truncating at 512 tokens cuts off most of the resume. It performed worse than keyword overlap ($\rho = +0.09$).

---

## 4. Honest Limitations & Project Implication
- **Limitations:** Small sample ($n = 150$), noisy human labels (inter-annotator $\kappa \approx 0.11$), single English dataset, heavy token truncation (especially for full-text MiniLM and Cross-Encoder), and zero-shot models not fine-tuned on recruitment data.
- **Implication for HireAI:** Replacing or supplementing pure keyword overlap with `all-MiniLM-L6-v2` semantic similarity is justified as a stronger, context-aware signal, while avoiding off-the-shelf MS MARCO cross-encoders without domain fine-tuning.
