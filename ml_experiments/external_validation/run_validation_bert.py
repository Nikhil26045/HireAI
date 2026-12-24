"""BERT semantic similarity external validation on 150 human-labeled pairs."""

import os
import sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pandas as pd
from sentence_transformers import CrossEncoder, SentenceTransformer

from chunking_bert import chunk_words
from metrics import bootstrap_ci, roc_auc, spearman_rank_corr
from metrics_bert import paired_bootstrap_spearman_diff, rank_average
from run_validation import (
    ADAPTER_DIR,
    BACKEND_DIR,
    LABEL_TO_INT,
    _install_backend_import_stubs,
    rebuild_150_pairs,
)

OUT_CSV = Path(__file__).resolve().parent / "results_bert.csv"


def _compute_baseline_a(pairs_df: pd.DataFrame) -> np.ndarray:
    """Method A: existing backend skill-overlap score."""
    _install_backend_import_stubs()
    sys.path.insert(0, str(BACKEND_DIR))
    sys.path.insert(0, str(ADAPTER_DIR))

    from app.services.resume_parser_service import parse_resume_text
    from app.services.resume_matching_service import calculate_match_score

    scores = []
    for _, row in pairs_df.iterrows():
        parsed_resume = parse_resume_text(row["resume_text"])
        parsed_job = parse_resume_text(row["job_text"])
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
        scores.append(float(match_res["score"]))
    return np.asarray(scores, dtype=float)


def _compute_minilm_full_and_chunked(pairs_df: pd.DataFrame):
    """Methods B (full text) and C (200-word / 40-overlap chunks) with all-MiniLM-L6-v2."""
    model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    tok = model.tokenizer
    max_seq = model.max_seq_length  # 256 for all-MiniLM-L6-v2

    # Token truncation stats for Method B
    job_lost = []
    res_lost = []
    for _, row in pairs_df.iterrows():
        j_len = len(tok.encode(row["job_text"], add_special_tokens=True, truncation=False))
        r_len = len(tok.encode(row["resume_text"], add_special_tokens=True, truncation=False))
        job_lost.append(max(0, j_len - max_seq))
        res_lost.append(max(0, r_len - max_seq))

    print(
        f"[Method B] all-MiniLM-L6-v2 max_seq_length={max_seq} | "
        f"avg tokens lost: job={np.mean(job_lost):.1f}, resume={np.mean(res_lost):.1f}"
    )

    # Method B: full-text cosine similarity
    j_embs = model.encode(pairs_df["job_text"].tolist(), normalize_embeddings=True, show_progress_bar=False)
    r_embs = model.encode(pairs_df["resume_text"].tolist(), normalize_embeddings=True, show_progress_bar=False)
    scores_b = np.sum(j_embs * r_embs, axis=1)

    # Method C: chunked (200 words, 40-word overlap), mean of max-per-job-chunk
    scores_c = []
    chunk_tok_lens = []
    for _, row in pairs_df.iterrows():
        j_chunks = chunk_words(row["job_text"], chunk_size=200, overlap=40)
        r_chunks = chunk_words(row["resume_text"], chunk_size=200, overlap=40)
        for ch in j_chunks + r_chunks:
            chunk_tok_lens.append(len(tok.encode(ch, add_special_tokens=True, truncation=False)))
        jc_emb = model.encode(j_chunks, normalize_embeddings=True, show_progress_bar=False)
        rc_emb = model.encode(r_chunks, normalize_embeddings=True, show_progress_bar=False)
        sim_matrix = jc_emb @ rc_emb.T  # (n_job_chunks, n_resume_chunks)
        max_per_job_chunk = np.max(sim_matrix, axis=1)
        scores_c.append(float(np.mean(max_per_job_chunk)))

    print(
        f"[Method C] 200-word/40-overlap chunks | "
        f"avg chunk token length={np.mean(chunk_tok_lens):.1f} (max_seq_length={max_seq})"
    )
    return scores_b, np.asarray(scores_c, dtype=float)


def _compute_cross_encoder(pairs_df: pd.DataFrame) -> np.ndarray:
    """Method D: cross-encoder/ms-marco-MiniLM-L-6-v2 on (job, resume) pairs."""
    ce = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2", max_length=512)
    pair_texts = list(zip(pairs_df["job_text"].tolist(), pairs_df["resume_text"].tolist()))
    scores_d = ce.predict(pair_texts, show_progress_bar=False)
    print(
        "[Method D] cross-encoder/ms-marco-MiniLM-L-6-v2 | max_length=512 "
        "(HuggingFace longest_first truncation cuts the longer sequence from the end)"
    )
    return np.asarray(scores_d, dtype=float)


def _report_method(name: str, scores: np.ndarray, y: np.ndarray, labels: pd.Series) -> None:
    sp = spearman_rank_corr(scores, y)
    sp_ci = bootstrap_ci(scores, y, spearman_rank_corr)
    gn_mask = labels.isin(["Good Fit", "No Fit"]).to_numpy()
    y_gn = (labels[gn_mask] == "Good Fit").astype(int).to_numpy()
    s_gn = scores[gn_mask]
    auc = roc_auc(y_gn, s_gn)
    auc_ci = bootstrap_ci(y_gn, s_gn, roc_auc)

    m_no = float(np.mean(scores[labels == "No Fit"]))
    m_pot = float(np.mean(scores[labels == "Potential Fit"]))
    m_good = float(np.mean(scores[labels == "Good Fit"]))
    print(
        f"{name:32s} | No={m_no:6.3f} Pot={m_pot:6.3f} Good={m_good:6.3f} | "
        f"Spearman={sp:+.4f} [{sp_ci[0]:+.4f}, {sp_ci[1]:+.4f}] | "
        f"AUC={auc:.4f} [{auc_ci[0]:.4f}, {auc_ci[1]:.4f}]"
    )


def main() -> None:
    pairs_df = rebuild_150_pairs()
    labels = pairs_df["author_label"]
    y = labels.map(LABEL_TO_INT).to_numpy()

    score_a = _compute_baseline_a(pairs_df)
    score_b, score_c = _compute_minilm_full_and_chunked(pairs_df)
    score_d = _compute_cross_encoder(pairs_df)
    score_e = rank_average(score_a, score_c)

    print("\n=== Method Results (n=150) ===")
    _report_method("A. Baseline (Skill Overlap)", score_a, y, labels)
    _report_method("B. MiniLM Full-Text", score_b, y, labels)
    _report_method("C. MiniLM Chunked (200/40)", score_c, y, labels)
    _report_method("D. Cross-Encoder (512)", score_d, y, labels)
    _report_method("E. Exploratory RankAvg(A,C)", score_e, y, labels)

    print("\n=== Paired Bootstrap Spearman Difference vs Baseline A ===")
    for name, sc in [
        ("B. MiniLM Full-Text", score_b),
        ("C. MiniLM Chunked (200/40)", score_c),
        ("D. Cross-Encoder (512)", score_d),
    ]:
        diff, (lo, hi) = paired_bootstrap_spearman_diff(sc, score_a, y)
        print(f"{name:32s} | diff={diff:+.4f} (95% CI: [{lo:+.4f}, {hi:+.4f}])")

    out_df = pd.DataFrame({
        "pair_no": pairs_df["pair_no"],
        "job_id": pairs_df["job_id"],
        "resume_id": pairs_df["resume_id"],
        "author_label": labels,
        "y": y,
        "score_a_baseline": np.round(score_a, 4),
        "score_b_minilm_full": np.round(score_b, 6),
        "score_c_minilm_chunked": np.round(score_c, 6),
        "score_d_cross_encoder": np.round(score_d, 6),
        "score_e_exploratory_rank_avg": np.round(score_e, 6),
    })
    out_df.to_csv(OUT_CSV, index=False)
    print(f"\nSaved per-pair scores to {OUT_CSV}")


if __name__ == "__main__":
    main()
