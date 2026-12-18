# External Validation of HireAI Resume–Job Matching

This folder contains an isolated external validation of HireAI's production resume-to-job matching (`backend/app/services/resume_parser_service.py` and `resume_matching_service.py`) against human fit labels from `resume-job-benchmark-audit` (`C:\datasets\hireai\audit`) and `cnamuangtoun/resume-job-description-fit` (`C:\datasets\hireai\resume-job-description-fit`).

- **No data is stored in this repo.** All datasets remain in `C:\datasets\hireai\`.
- **No PII or raw text** is written to any file or log in this repo.
- **No tuning** was performed on the 150 test pairs.

## Files
- `id_utils.py`: Exact text-cleaning and MD5-hashing functions from `01_data_preparation.ipynb`.
- `metrics.py`: Plain Python / NumPy implementations of Spearman $\rho$, ROC-AUC, bootstrap 95% CIs, accuracy, and Cohen's $\kappa$ (plain and quadratic-weighted).
- `run_validation.py`: Rebuilds the 150 pairs, runs the real backend functions (with `sqlalchemy`/`app.models` stubbed in `sys.modules` and duck-typed `SimpleNamespace` requirement objects), and prints all metrics and 5 disagreement cases.
- `test_external_validation.py`: `unittest` suite for metrics and ID reproduction (skips ID test if `C:\datasets\hireai` is absent).
- `RESULTS.md`: Full results table, error analysis, and honest conclusions.

## How to Run
```bash
# Run unit tests (works without dataset on disk; skips ID test if missing)
C:\venvs\hireai-backend310\Scripts\python.exe -m unittest ml_experiments/external_validation/test_external_validation.py -v

# Run full validation (requires C:\datasets\hireai\)
C:\venvs\hireai-backend310\Scripts\python.exe ml_experiments/external_validation/run_validation.py
```
