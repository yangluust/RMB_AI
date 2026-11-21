"""Shared helpers for the RMB_slides vs. current-baseline discrepancy analysis.

All estimation is plain OLS/LPM with absorbed fixed effects and cluster-robust
CR1 covariance.  Nothing here writes to the protected baseline modules.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def _codes(values: pd.Series) -> np.ndarray:
    return pd.factorize(values.astype(str), sort=True)[0].astype(np.int64)


def absorb(frame: pd.DataFrame, columns: list[str], group_columns: list[str],
           tol: float = 1e-10, max_iter: int = 500) -> tuple[np.ndarray, list[int]]:
    """Iteratively demean ``columns`` on additive fixed-effect groups."""
    values = frame[columns].to_numpy(float).copy()
    groups = [_codes(frame[g]) for g in group_columns]
    levels = [int(g.max()) + 1 for g in groups]
    counts = [np.bincount(g, minlength=n).astype(float) for g, n in zip(groups, levels)]
    for _ in range(max_iter):
        before = values.copy()
        for g, n in zip(groups, counts):
            for j in range(values.shape[1]):
                sums = np.bincount(g, weights=values[:, j], minlength=len(n))
                means = np.divide(sums, n, out=np.zeros_like(sums), where=n > 0)
                values[:, j] -= means[g]
        if np.max(np.abs(values - before)) < tol:
            break
    return values, levels


def ols_cluster(y: np.ndarray, X: np.ndarray, frame: pd.DataFrame,
                group_columns: list[str], cluster_columns: list[str] | None,
                fe_levels: list[int] | None = None) -> dict:
    """OLS on absorbed data with one-way or multiway CGM cluster covariance.

    ``X`` must include a constant column if the model has an intercept.
    ``fe_levels`` is used only for the CR1 small-sample factor.
    """
    n, k = X.shape
    xtx_inv = np.linalg.pinv(X.T @ X)
    beta = xtx_inv @ (X.T @ y)
    resid = y - X @ beta
    if cluster_columns is None:
        meat = (X * resid[:, None]).T @ (X * resid[:, None])
        g = n
    else:
        codes = [_codes(frame[c]) for c in cluster_columns]
        ng = [int(c.max()) + 1 for c in codes]
        # CGM inclusion-exclusion over all non-empty subsets of dimensions
        meat = np.zeros((k, k))
        dims = len(codes)
        for mask in range(1, 1 << dims):
            chosen = [d for d in range(dims) if mask & (1 << d)]
            # cluster id is the tuple of chosen dimensions
            if len(chosen) == 1:
                cid = codes[chosen[0]]
                total = ng[chosen[0]]
            else:
                cid = pd.MultiIndex.from_arrays([codes[d] for d in chosen]).factorize()[0]
                total = int(cid.max()) + 1
            scores = np.zeros((total, k))
            np.add.at(scores, cid, X * resid[:, None])
            sign = (-1) ** (len(chosen) + 1)
            meat += sign * (scores.T @ scores)
        g = min(ng)
    dfc = 1.0
    if fe_levels is not None:
        dfc = (n - 1.0) / max(n - k - sum(l - 1 for l in fe_levels), 1.0)
    cov = dfc * xtx_inv @ meat @ xtx_inv
    se = np.sqrt(np.clip(np.diag(cov), 0, np.inf))
    tstat = beta / se
    pval = 2 * stats.t.sf(np.abs(tstat), max(g - 1, 1))
    return {"beta": beta, "se": se, "t": tstat, "p": pval, "n": n,
            "cov": cov, "clusters": g, "resid": resid}


def add_constant(frame: pd.DataFrame, terms: list[str]) -> np.ndarray:
    return np.column_stack([np.ones(len(frame)), frame[terms].to_numpy(float)])


def stars(p: float) -> str:
    return "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.10 else ""
