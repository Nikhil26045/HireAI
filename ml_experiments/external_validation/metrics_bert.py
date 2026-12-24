"""Paired bootstrap and rank-averaging helpers for BERT validation."""

from typing import Sequence, Tuple
import numpy as np

from metrics import _rankdata, spearman_rank_corr


def paired_bootstrap_spearman_diff(
    score_new: Sequence[float],
    score_base: Sequence[float],
    y: Sequence[float],
    n_boot: int = 2000,
    seed: int = 42,
    alpha: float = 0.05,
) -> Tuple[float, Tuple[float, float]]:
    """Return (rho_new - rho_base, (ci_low, ci_high)) via paired bootstrap."""
    s_new = np.asarray(score_new, dtype=float)
    s_base = np.asarray(score_base, dtype=float)
    ya = np.asarray(y, dtype=float)
    n = len(ya)

    obs_diff = spearman_rank_corr(s_new, ya) - spearman_rank_corr(s_base, ya)

    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        r_new = spearman_rank_corr(s_new[idx], ya[idx])
        r_base = spearman_rank_corr(s_base[idx], ya[idx])
        if not (np.isnan(r_new) or np.isnan(r_base)):
            diffs.append(r_new - r_base)

    lo = float(np.percentile(diffs, 100.0 * (alpha / 2.0)))
    hi = float(np.percentile(diffs, 100.0 * (1.0 - alpha / 2.0)))
    return float(obs_diff), (lo, hi)


def rank_average(score_a: Sequence[float], score_b: Sequence[float]) -> np.ndarray:
    """Average normalized ranks in [0, 1] of two score arrays."""
    ra = _rankdata(np.asarray(score_a, dtype=float)) / len(score_a)
    rb = _rankdata(np.asarray(score_b, dtype=float)) / len(score_b)
    return 0.5 * (ra + rb)
