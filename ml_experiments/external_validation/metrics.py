"""Plain Python / NumPy evaluation metrics for external validation."""

from typing import Callable, Sequence, Tuple
import numpy as np


def _rankdata(a: np.ndarray) -> np.ndarray:
    """Average-tie ranking in plain NumPy."""
    n = len(a)
    order = np.argsort(a, kind="mergesort")
    sorted_a = a[order]
    ranks = np.empty(n, dtype=float)
    i = 0
    while i < n:
        j = i
        while j + 1 < n and sorted_a[j + 1] == sorted_a[i]:
            j += 1
        avg_rank = 0.5 * (i + j) + 1.0
        ranks[order[i : j + 1]] = avg_rank
        i = j + 1
    return ranks


def spearman_rank_corr(x: Sequence[float], y: Sequence[float]) -> float:
    """Spearman rank correlation between x and y."""
    xa = np.asarray(x, dtype=float)
    ya = np.asarray(y, dtype=float)
    if len(xa) < 2 or len(xa) != len(ya):
        return float("nan")
    rx = _rankdata(xa)
    ry = _rankdata(ya)
    rx -= rx.mean()
    ry -= ry.mean()
    denom = np.sqrt(np.sum(rx ** 2) * np.sum(ry ** 2))
    if denom == 0.0:
        return 0.0
    return float(np.sum(rx * ry) / denom)


def roc_auc(y_true: Sequence[int], y_score: Sequence[float]) -> float:
    """ROC-AUC for binary labels {0, 1} using rank-sum (Mann-Whitney U)."""
    yt = np.asarray(y_true, dtype=int)
    ys = np.asarray(y_score, dtype=float)
    pos = yt == 1
    neg = yt == 0
    n_pos = int(np.sum(pos))
    n_neg = int(np.sum(neg))
    if n_pos == 0 or n_neg == 0:
        return float("nan")
    ranks = _rankdata(ys)
    pos_rank_sum = float(np.sum(ranks[pos]))
    u = pos_rank_sum - n_pos * (n_pos + 1) / 2.0
    return float(u / (n_pos * n_neg))


def bootstrap_ci(
    x: Sequence[float],
    y: Sequence[float],
    stat_fn: Callable[[np.ndarray, np.ndarray], float],
    n_boot: int = 2000,
    seed: int = 42,
    alpha: float = 0.05,
) -> Tuple[float, float]:
    """Non-parametric bootstrap (1 - alpha) confidence interval."""
    xa = np.asarray(x)
    ya = np.asarray(y)
    n = len(xa)
    rng = np.random.default_rng(seed)
    stats = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        val = stat_fn(xa[idx], ya[idx])
        if not np.isnan(val):
            stats.append(val)
    if not stats:
        return (float("nan"), float("nan"))
    lo = float(np.percentile(stats, 100.0 * (alpha / 2.0)))
    hi = float(np.percentile(stats, 100.0 * (1.0 - alpha / 2.0)))
    return (lo, hi)


def accuracy(y1: Sequence[int], y2: Sequence[int]) -> float:
    """Exact agreement rate."""
    a = np.asarray(y1)
    b = np.asarray(y2)
    return float(np.mean(a == b))


def cohens_kappa(
    y1: Sequence[int],
    y2: Sequence[int],
    weights: str | None = None,
    n_classes: int = 3,
) -> float:
    """Cohen's kappa (weights=None for unweighted, weights='quadratic' for quadratic)."""
    a = np.asarray(y1, dtype=int)
    b = np.asarray(y2, dtype=int)
    n = len(a)
    if n == 0:
        return float("nan")
    O = np.zeros((n_classes, n_classes), dtype=float)
    for i, j in zip(a, b):
        O[i, j] += 1.0
    O /= n
    hist_a = O.sum(axis=1)
    hist_b = O.sum(axis=0)
    E = np.outer(hist_a, hist_b)

    if weights is None:
        W = np.ones((n_classes, n_classes), dtype=float) - np.eye(n_classes, dtype=float)
    elif weights == "quadratic":
        idx = np.arange(n_classes, dtype=float)
        W = ((idx[:, None] - idx[None, :]) ** 2) / ((n_classes - 1) ** 2)
    else:
        raise ValueError(f"Unsupported weights: {weights}")

    denom = float(np.sum(W * E))
    if denom == 0.0:
        return 0.0
    return float(1.0 - np.sum(W * O) / denom)
