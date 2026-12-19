"""External validation of HireAI backend resume-job matching on 150 human-labeled pairs."""

import sys
import types
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pandas as pd
from datasets import load_from_disk

from id_utils import clean_text, make_id
from metrics import (
    accuracy,
    bootstrap_ci,
    cohens_kappa,
    roc_auc,
    spearman_rank_corr,
)

REPO_PROJECT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_PROJECT_DIR / "backend"
ADAPTER_DIR = REPO_PROJECT_DIR / "ml_experiments" / "candidate_scoring_prototype"

DATA_ROOT = Path("C:/datasets/hireai")
HF_DATASET_DIR = DATA_ROOT / "resume-job-description-fit"
AUTHOR_LABELS_CSV = DATA_ROOT / "audit" / "release" / "labels" / "author_labels.csv"
SECOND_LABELS_CSV = DATA_ROOT / "audit" / "release" / "labels" / "second_annotator_labels.csv"

LABEL_TO_INT = {"No Fit": 0, "Potential Fit": 1, "Good Fit": 2}


def _install_backend_import_stubs() -> None:
    """Stub sqlalchemy and app.models.* in sys.modules so backend services import without DB deps."""
    if "sqlalchemy" not in sys.modules:
        sa = types.ModuleType("sqlalchemy")
        sa_orm = types.ModuleType("sqlalchemy.orm")
        sa_orm.Session = object
        sa.orm = sa_orm
        sys.modules["sqlalchemy"] = sa
        sys.modules["sqlalchemy.orm"] = sa_orm

    model_attrs = {
        "app.models": [],
        "app.models.parsed_resume": ["ParsedResume"],
        "app.models.resume": ["Resume", "ResumeProcessingStatus"],
        "app.models.application": ["Application"],
        "app.models.candidate_score": ["CandidateScore"],
        "app.models.score_breakdown": ["ScoreBreakdown"],
        "app.models.job_requirement": ["JobRequirement"],
    }
    for mod_name, attrs in model_attrs.items():
        if mod_name not in sys.modules:
            mod = types.ModuleType(mod_name)
            for attr in attrs:
                setattr(mod, attr, type(attr, (), {}))
            sys.modules[mod_name] = mod


def rebuild_150_pairs() -> pd.DataFrame:
    """Rebuild the 150 audit pairs with full text by matching MD5-hashed IDs."""
    ds = load_from_disk(str(HF_DATASET_DIR))
    job_lookup = {}
    resume_lookup = {}
    for split in ds:
        for row in ds[split]:
            jt = clean_text(row["job_description_text"])
            rt = clean_text(row["resume_text"])
            job_lookup[make_id(jt, "J")] = jt
            resume_lookup[make_id(rt, "R")] = rt

    author_df = pd.read_csv(AUTHOR_LABELS_CSV)
    author_df["job_text"] = author_df["job_id"].map(job_lookup)
    author_df["resume_text"] = author_df["resume_id"].map(resume_lookup)

    recovered = int((author_df["job_text"].notna() & author_df["resume_text"].notna()).sum())
    print(f"Recovered pairs: {recovered} / {len(author_df)}")
    if recovered != 150:
        raise RuntimeError(f"Expected 150 recovered pairs, got {recovered}. Stopping.")
    return author_df


def main() -> None:
    pairs_df = rebuild_150_pairs()

    _install_backend_import_stubs()
    sys.path.insert(0, str(BACKEND_DIR))
    sys.path.insert(0, str(ADAPTER_DIR))

    from app.services.resume_parser_service import parse_resume_text
    from app.services.resume_matching_service import calculate_match_score
    from feature_adapter import from_match_result

    records = []
    for _, row in pairs_df.iterrows():
        parsed_resume = parse_resume_text(row["resume_text"])
        parsed_job = parse_resume_text(row["job_text"])

        resume_skills = parsed_resume.get("skills", []) or []
        job_skills = parsed_job.get("skills", []) or []

        requirements = [
            SimpleNamespace(
                id=f"req_{i}",
                requirement_type="skill",
                requirement_name=skill,
                importance=3,
            )
            for i, skill in enumerate(job_skills)
        ]

        match_res = calculate_match_score(
            requirements=requirements,
            parsed_data=parsed_resume,
            raw_text=row["resume_text"],
        )
        adapter_feats, _ = from_match_result(match_res)

        r_set = {s.lower().strip() for s in resume_skills if str(s).strip()}
        j_set = {s.lower().strip() for s in job_skills if str(s).strip()}
        naive_overlap = (len(r_set & j_set) / len(j_set)) if j_set else 0.0

        records.append({
            "pair_no": int(row["pair_no"]),
            "job_id": row["job_id"],
            "resume_id": row["resume_id"],
            "author_label": row["author_label"],
            "y": LABEL_TO_INT[row["author_label"]],
            "backend_score": float(match_res["score"]),
            "naive_overlap": float(naive_overlap),
            "required_skills_matched": adapter_feats["required_skills_matched"],
            "missing_required_skills": adapter_feats["missing_required_skills"],
            "overall_jd_relevance": adapter_feats["overall_jd_relevance"],
            "resume_skills": sorted(r_set),
            "job_skills": sorted(j_set),
        })

    res_df = pd.DataFrame(records)
    y = res_df["y"].to_numpy()
    b_score = res_df["backend_score"].to_numpy()
    n_score = res_df["naive_overlap"].to_numpy()

    # Spearman + 95% bootstrap CI
    sp_backend = spearman_rank_corr(b_score, y)
    sp_backend_ci = bootstrap_ci(b_score, y, spearman_rank_corr)
    sp_naive = spearman_rank_corr(n_score, y)
    sp_naive_ci = bootstrap_ci(n_score, y, spearman_rank_corr)

    # Mean score per human class
    print("\n=== Mean Score per Human Class (n=150) ===")
    for lbl in ["No Fit", "Potential Fit", "Good Fit"]:
        sub = res_df[res_df["author_label"] == lbl]
        print(
            f"{lbl:15s} (n={len(sub):2d}): "
            f"backend_mean={sub['backend_score'].mean():.2f}, "
            f"naive_overlap_mean={sub['naive_overlap'].mean():.4f}"
        )

    # ROC-AUC for Good Fit (1) vs No Fit (0)
    gn_df = res_df[res_df["author_label"].isin(["Good Fit", "No Fit"])]
    y_gn = (gn_df["author_label"] == "Good Fit").astype(int).to_numpy()
    b_gn = gn_df["backend_score"].to_numpy()
    n_gn = gn_df["naive_overlap"].to_numpy()

    auc_backend = roc_auc(y_gn, b_gn)
    auc_backend_ci = bootstrap_ci(y_gn, b_gn, roc_auc)
    auc_naive = roc_auc(y_gn, n_gn)
    auc_naive_ci = bootstrap_ci(y_gn, n_gn, roc_auc)

    print("\n=== Validation Metrics ===")
    print(f"Backend Spearman rho : {sp_backend:.4f} (95% CI: [{sp_backend_ci[0]:.4f}, {sp_backend_ci[1]:.4f}])")
    print(f"Naive   Spearman rho : {sp_naive:.4f} (95% CI: [{sp_naive_ci[0]:.4f}, {sp_naive_ci[1]:.4f}])")
    print(f"Backend AUC (Good/No): {auc_backend:.4f} (95% CI: [{auc_backend_ci[0]:.4f}, {auc_backend_ci[1]:.4f}])")
    print(f"Naive   AUC (Good/No): {auc_naive:.4f} (95% CI: [{auc_naive_ci[0]:.4f}, {auc_naive_ci[1]:.4f}])")

    # Inter-annotator agreement on 40 shared pairs
    sec_df = pd.read_csv(SECOND_LABELS_CSV)
    merged = res_df.merge(sec_df, on=["pair_no", "job_id", "resume_id"], how="inner")
    y1 = merged["author_label"].map(LABEL_TO_INT).to_numpy()
    y2 = merged["second_annotator_label"].map(LABEL_TO_INT).to_numpy()
    acc = accuracy(y1, y2)
    kappa_plain = cohens_kappa(y1, y2, weights=None)
    kappa_quad = cohens_kappa(y1, y2, weights="quadratic")
    print(f"\n=== Inter-Annotator Agreement (n={len(merged)}) ===")
    print(f"Accuracy             : {acc:.4f}")
    print(f"Cohen's kappa (plain): {kappa_plain:.4f}")
    print(f"Cohen's kappa (quad) : {kappa_quad:.4f}")

    # 5 clear disagreements (IDs, labels, scores, extracted skills ONLY)
    high_no_fit = res_df[res_df["author_label"] == "No Fit"].sort_values("backend_score", ascending=False).head(3)
    low_good_fit = res_df[res_df["author_label"] == "Good Fit"].sort_values("backend_score", ascending=True).head(2)
    disagreements = pd.concat([high_no_fit, low_good_fit], ignore_index=True)

    print("\n=== 5 Clear Disagreements (No Raw Text / No PII) ===")
    for _, r in disagreements.iterrows():
        print(
            f"pair_no={r['pair_no']} | {r['job_id']} | {r['resume_id']} | "
            f"human={r['author_label']} | backend_score={r['backend_score']:.2f} | "
            f"naive_overlap={r['naive_overlap']:.3f}"
        )
        print(f"  job_skills   : {r['job_skills']}")
        print(f"  resume_skills: {r['resume_skills']}")


if __name__ == "__main__":
    main()
