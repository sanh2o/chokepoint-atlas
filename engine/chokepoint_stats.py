"""
ChokepointAtlas — Deterministic Econometric, Concentration & Regime-Shift Statistics.

Zero-LLM. Includes bootstrap CIs, HHI, Shannon effective count, Gini,
paired mass-balance rerouting ratios, and Newey-West HAC OLS lag elasticity.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from scipy import stats


def concentration_metrics(values: np.ndarray | list[float]) -> dict[str, Any]:
    """
    Computes HHI (0..10000), normalized HHI, Shannon H' (nats), Effective Node Count exp(H'),
    Gini coefficient, Top-1 share, Top-3 share, and Top-5 share.
    """
    arr = np.asarray(values, dtype=float)
    arr = arr[np.isfinite(arr) & (arr > 0)]
    if arr.size == 0:
        return {
            "n": 0, "total": 0.0, "hhi": 0.0, "shannon_h": 0.0, "effective_n": 0.0,
            "gini": 0.0, "top1_share": 0.0, "top3_share": 0.0, "top5_share": 0.0,
        }
    total = float(arr.sum())
    shares = np.sort(arr / total)[::-1]
    hhi = float(np.sum((shares * 100.0) ** 2))
    shannon_h = float(-np.sum(shares * np.log(shares)))
    effective_n = float(math.exp(shannon_h))

    # Gini on ascending sorted values
    asc = np.sort(arr)
    n = asc.size
    idx = np.arange(1, n + 1, dtype=float)
    gini = float((2.0 * np.sum(idx * asc)) / (n * np.sum(asc)) - (n + 1.0) / n)
    gini = max(0.0, min(1.0, gini))

    return {
        "n": int(n),
        "total": round(total, 4),
        "hhi": round(hhi, 2),
        "shannon_h": round(shannon_h, 4),
        "effective_n": round(effective_n, 4),
        "gini": round(gini, 4),
        "top1_share": round(float(shares[0]), 6),
        "top3_share": round(float(shares[:3].sum()), 6),
        "top5_share": round(float(shares[:5].sum()), 6),
    }


def bootstrap_diff_pct(
    baseline: np.ndarray | list[float],
    shock: np.ndarray | list[float],
    n_boot: int = 2000,
    seed: int = 20261223,
) -> dict[str, Any]:
    """
    Compares mean(shock) vs mean(baseline) with percentile bootstrap 95% CI
    for % change, absolute delta, and Welch's t-test p-value.
    """
    b = np.asarray(baseline, dtype=float)
    s = np.asarray(shock, dtype=float)
    b = b[np.isfinite(b)]
    s = s[np.isfinite(s)]
    if b.size == 0 or s.size == 0:
        raise ValueError("baseline and shock arrays must be non-empty.")

    mean_b = float(b.mean())
    mean_s = float(s.mean())
    delta = mean_s - mean_b
    pct = (100.0 * delta / mean_b) if abs(mean_b) > 1e-12 else 0.0

    rng = np.random.default_rng(seed)
    idx_b = rng.integers(0, b.size, size=(n_boot, b.size))
    idx_s = rng.integers(0, s.size, size=(n_boot, s.size))
    boot_b = b[idx_b].mean(axis=1)
    boot_s = s[idx_s].mean(axis=1)
    boot_delta = boot_s - boot_b
    boot_pct = np.where(np.abs(boot_b) > 1e-12, 100.0 * boot_delta / boot_b, 0.0)

    t_stat, p_val = stats.ttest_ind(s, b, equal_var=False)
    if not np.isfinite(p_val):
        p_val = 1.0

    return {
        "n_baseline": int(b.size),
        "n_shock": int(s.size),
        "mean_baseline": round(mean_b, 4),
        "mean_shock": round(mean_s, 4),
        "delta_abs": round(delta, 4),
        "delta_ci95": [round(float(np.percentile(boot_delta, 2.5)), 4), round(float(np.percentile(boot_delta, 97.5)), 4)],
        "pct_change": round(pct, 4),
        "pct_ci95": [round(float(np.percentile(boot_pct, 2.5)), 4), round(float(np.percentile(boot_pct, 97.5)), 4)],
        "welch_t": round(float(t_stat) if np.isfinite(t_stat) else 0.0, 4),
        "welch_p": float(p_val),
    }


def paired_absorption_ratio(delta_primary: float, delta_detour: float) -> dict[str, Any]:
    """
    Computes detour absorption ratio = delta_detour / |delta_primary| when primary declines.
    """
    if delta_primary >= 0:
        return {"primary_declined": False, "absorption_ratio": None, "absorption_pct": None}
    ratio = delta_detour / abs(delta_primary)
    return {
        "primary_declined": True,
        "delta_primary": round(float(delta_primary), 4),
        "delta_detour": round(float(delta_detour), 4),
        "absorption_ratio": round(float(ratio), 4),
        "absorption_pct": round(float(ratio * 100.0), 2),
    }


def ols_newey_west(
    x: np.ndarray | list[float],
    y: np.ndarray | list[float],
    max_lag: int = 30,
) -> dict[str, Any]:
    """
    Simple OLS (y = a + b*x) with Newey-West HAC covariance matrix to handle
    autocorrelation in daily hydro-climate / transit time series.
    """
    xv = np.asarray(x, dtype=float)
    yv = np.asarray(y, dtype=float)
    mask = np.isfinite(xv) & np.isfinite(yv)
    xv, yv = xv[mask], yv[mask]
    n = xv.size
    if n < 20:
        raise ValueError("Need at least 20 observations for Newey-West OLS.")

    X = np.column_stack([np.ones(n), xv])
    XtX_inv = np.linalg.inv(X.T @ X)
    beta = XtX_inv @ (X.T @ yv)
    resid = yv - X @ beta

    # Meat matrix S with Bartlett kernel weights
    scores = X * resid[:, None]
    S = scores.T @ scores
    L = min(max_lag, max(1, n // 4))
    for lag in range(1, L + 1):
        w = 1.0 - lag / (L + 1.0)
        G = scores[lag:].T @ scores[:-lag]
        S += w * (G + G.T)

    cov_nw = XtX_inv @ S @ XtX_inv
    se_nw = np.sqrt(np.maximum(np.diag(cov_nw), 1e-18))
    t_stats = beta / se_nw
    p_vals = 2.0 * (1.0 - stats.t.cdf(np.abs(t_stats), df=max(n - 2, 1)))

    ss_tot = float(np.sum((yv - yv.mean()) ** 2))
    ss_res = float(np.sum(resid ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
    corr = float(np.corrcoef(xv, yv)[0, 1]) if xv.std() > 0 and yv.std() > 0 else 0.0

    return {
        "n": int(n),
        "max_lag": int(L),
        "intercept": round(float(beta[0]), 6),
        "slope": round(float(beta[1]), 6),
        "slope_se_nw": round(float(se_nw[1]), 6),
        "slope_t_nw": round(float(t_stats[1]), 4),
        "slope_p_nw": float(p_vals[1]),
        "r2": round(float(r2), 4),
        "pearson_r": round(corr, 4),
        "slope_ci95_nw": [
            round(float(beta[1] - 1.96 * se_nw[1]), 6),
            round(float(beta[1] + 1.96 * se_nw[1]), 6),
        ],
    }


def ols_newey_west_multi(
    X: np.ndarray | list[list[float]],
    y: np.ndarray | list[float],
    feature_names: list[str] | None = None,
    max_lag: int = 30,
) -> dict[str, Any]:
    """
    Multivariate OLS (y = X*beta) with Newey-West HAC covariance matrix (Bartlett kernel).
    X must already include a constant column (typically named 'intercept') if desired.
    """
    Xm = np.asarray(X, dtype=float)
    yv = np.asarray(y, dtype=float)
    if Xm.ndim != 2:
        raise ValueError("X must be 2D.")
    mask = np.isfinite(yv) & np.all(np.isfinite(Xm), axis=1)
    Xm, yv = Xm[mask], yv[mask]
    n, k = Xm.shape
    if n < max(20, k + 5):
        raise ValueError(f"Need more observations for multivariate Newey-West OLS (n={n}, k={k}).")

    names = feature_names if (feature_names and len(feature_names) == k) else [f"x{i}" for i in range(k)]
    # Use pinv for numerical stability with seasonal dummies
    XtX_inv = np.linalg.pinv(Xm.T @ Xm)
    beta = XtX_inv @ (Xm.T @ yv)
    resid = yv - Xm @ beta

    scores = Xm * resid[:, None]
    S = scores.T @ scores
    L = min(max_lag, max(1, n // 4))
    for lag in range(1, L + 1):
        w = 1.0 - lag / (L + 1.0)
        G = scores[lag:].T @ scores[:-lag]
        S += w * (G + G.T)

    cov_nw = XtX_inv @ S @ XtX_inv
    se_nw = np.sqrt(np.maximum(np.diag(cov_nw), 1e-18))
    t_stats = beta / se_nw
    p_vals = 2.0 * (1.0 - stats.t.cdf(np.abs(t_stats), df=max(n - k, 1)))

    ss_tot = float(np.sum((yv - yv.mean()) ** 2))
    ss_res = float(np.sum(resid ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0

    coefs = {}
    for i, nm in enumerate(names):
        coefs[nm] = {
            "beta": round(float(beta[i]), 6),
            "se_nw": round(float(se_nw[i]), 6),
            "t_nw": round(float(t_stats[i]), 4),
            "p_nw": float(p_vals[i]),
            "ci95_nw": [
                round(float(beta[i] - 1.96 * se_nw[i]), 6),
                round(float(beta[i] + 1.96 * se_nw[i]), 6),
            ],
        }

    return {
        "n": int(n),
        "k": int(k),
        "max_lag": int(L),
        "r2": round(float(r2), 4),
        "coefficients": coefs,
    }
