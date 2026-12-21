"""Fractional-logit estimating equations with province-clustered inference."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit, xlogy
from scipy.stats import f as f_dist
from scipy.stats import t as t_dist


SEED = 20261124
EPS = 1e-9


def read_csv(path: Path, **kwargs) -> pd.DataFrame:
    return pd.read_csv(
        path,
        dtype={"block_id": str, "video_id": str, "source_video_id": str},
        **kwargs,
    )


def save_csv(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, encoding="utf-8-sig")


def save_json(path: Path, payload: dict | list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(_json_safe(payload), ensure_ascii=False, indent=2, allow_nan=False),
        encoding="utf-8",
    )


def _json_safe(value):
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        number = float(value)
        return number if np.isfinite(number) else None
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, (pd.Timestamp,)):
        return value.isoformat()
    return value


@dataclass
class FractionalFit:
    beta: np.ndarray
    mu: np.ndarray
    pvar: np.ndarray
    xtwx_inv: np.ndarray
    xtwx: np.ndarray
    deviance: float
    iterations: int
    converged: bool
    rank: int
    condition: float


def _require_design(x: np.ndarray) -> None:
    if not np.isfinite(x).all():
        raise ValueError("design_contains_nonfinite")
    rank = int(np.linalg.matrix_rank(x))
    if rank < x.shape[1]:
        raise ValueError(f"rank_deficient:{rank}/{x.shape[1]}")


def fit_fractional(
    x: np.ndarray,
    y: np.ndarray,
    weights: np.ndarray | None = None,
    max_iter: int = 250,
    tol: float = 1e-9,
) -> FractionalFit:
    """Fit E[y|x] = expit(x beta) by Bernoulli quasi-likelihood."""

    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if x.ndim != 2:
        raise ValueError("x_must_be_2d")
    if len(y) != len(x):
        raise ValueError("x_y_length_mismatch")
    if not np.isfinite(y).all():
        raise ValueError("outcome_contains_nonfinite")
    if np.any(y < -1e-12) or np.any(y > 1 + 1e-12):
        raise ValueError("outcome_outside_0_1")
    y = np.clip(y, 0.0, 1.0)
    _require_design(x)
    n, p = x.shape
    w = np.ones(n) if weights is None else np.asarray(weights, dtype=float)
    if len(w) != n or not np.isfinite(w).all() or np.any(w <= 0):
        raise ValueError("invalid_weights")

    y_clip = np.clip(y, 1e-6, 1 - 1e-6)
    beta = np.linalg.lstsq(x, np.log(y_clip / (1 - y_clip)), rcond=None)[0]
    old_dev = np.inf
    converged = False
    iteration = 0

    for iteration in range(1, max_iter + 1):
        eta = np.clip(x @ beta, -30.0, 30.0)
        mu = np.clip(expit(eta), EPS, 1 - EPS)
        pvar = np.clip(mu * (1 - mu), EPS, None)
        wt = w * pvar
        xtwx = x.T @ (wt[:, None] * x)
        pseudo = eta + (y - mu) / pvar
        rhs = x.T @ (wt * pseudo)
        try:
            beta_new = np.linalg.solve(xtwx, rhs)
        except np.linalg.LinAlgError as exc:
            raise ValueError("singular_information_matrix") from exc

        dev = 2.0 * float(
            np.sum(
                w
                * (
                    xlogy(y, np.clip(y, 0, 1) / mu)
                    + xlogy(1 - y, np.clip(1 - y, 0, 1) / (1 - mu))
                )
            )
        )
        step = float(np.max(np.abs(beta_new - beta)))
        if step < tol * (1.0 + float(np.max(np.abs(beta_new)))):
            beta = beta_new
            converged = True
            break
        if np.isfinite(old_dev) and abs(dev - old_dev) < tol * (1.0 + abs(dev)):
            beta = beta_new
            converged = True
            break
        beta = beta_new
        old_dev = dev

    eta = np.clip(x @ beta, -30.0, 30.0)
    mu = np.clip(expit(eta), EPS, 1 - EPS)
    pvar = np.clip(mu * (1 - mu), EPS, None)
    wt = w * pvar
    xtwx = x.T @ (wt[:, None] * x)
    try:
        xtwx_inv = np.linalg.inv(xtwx)
    except np.linalg.LinAlgError:
        xtwx_inv = np.linalg.pinv(xtwx)
    dev = 2.0 * float(
        np.sum(
            w
            * (
                xlogy(y, np.clip(y, 0, 1) / mu)
                + xlogy(1 - y, np.clip(1 - y, 0, 1) / (1 - mu))
            )
        )
    )
    return FractionalFit(
        beta=beta,
        mu=mu,
        pvar=pvar,
        xtwx_inv=xtwx_inv,
        xtwx=xtwx,
        deviance=dev,
        iterations=iteration,
        converged=converged,
        rank=int(np.linalg.matrix_rank(x)),
        condition=float(np.linalg.cond(x)),
    )


def cluster_cov(
    fit: FractionalFit,
    x: np.ndarray,
    y: np.ndarray,
    clusters: np.ndarray,
    weights: np.ndarray | None = None,
) -> tuple[np.ndarray, int]:
    """CR1 cluster-robust covariance for one fractional-logit equation."""

    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    clusters = np.asarray(clusters)
    n, p = x.shape
    w = np.ones(n) if weights is None else np.asarray(weights, dtype=float)
    score = (w * (y - fit.mu))[:, None] * x
    groups = np.unique(clusters)
    scores = np.vstack([score[clusters == group].sum(axis=0) for group in groups])
    meat = scores.T @ scores
    g = len(groups)
    correction = (g / max(g - 1, 1)) * ((n - 1) / max(n - p, 1))
    cov = correction * (fit.xtwx_inv @ meat @ fit.xtwx_inv)
    return 0.5 * (cov + cov.T), g


def standardized_terms(
    frame: pd.DataFrame, terms: list[str]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    z = frame.copy()
    rows = []
    for term in terms:
        values = pd.to_numeric(frame[term], errors="coerce").astype(float)
        mean = float(values.mean())
        sd = float(values.std(ddof=0))
        if not np.isfinite(sd) or sd <= 1e-12:
            raise ValueError(f"zero_variance_term:{term}")
        z[term] = (values - mean) / sd
        rows.append({"term": term, "mean": mean, "sd": sd})
    return z, pd.DataFrame(rows)


def control_columns(frame: pd.DataFrame, controls: list[str]) -> pd.DataFrame:
    out = pd.DataFrame(index=frame.index)
    for control in controls:
        values = pd.to_numeric(frame[control], errors="coerce").astype(float)
        if values.isna().any():
            raise ValueError(f"control_missing:{control}")
        out[f"log_{control}"] = np.log1p(values.to_numpy())
    return out


def _make_design(
    frame: pd.DataFrame,
    controls: pd.DataFrame,
    terms: list[str],
) -> tuple[np.ndarray, list[str]]:
    cols = [np.ones(len(frame))]
    names = ["const"]
    for name in controls.columns:
        cols.append(controls[name].to_numpy(dtype=float))
        names.append(name)
    for term in terms:
        cols.append(frame[term].to_numpy(dtype=float))
        names.append(term)
    return np.column_stack(cols), names


def equation_design(
    frame: pd.DataFrame, controls: list[str], terms: list[str]
) -> tuple[np.ndarray, list[str]]:
    ctrl = control_columns(frame, controls)
    return _make_design(frame, ctrl, terms)


def fit_system(
    frame: pd.DataFrame,
    outcomes: list[str],
    terms: list[str],
    controls_by_outcome: dict[str, list[str]],
    weights: np.ndarray | None = None,
    covariance: bool = True,
    max_iter: int = 250,
) -> dict:
    """Fit separate fractional logits and stack their clustered estimating equations."""

    n = len(frame)
    if weights is not None:
        weights = np.asarray(weights, dtype=float)
        if len(weights) != n or np.any(weights <= 0):
            raise ValueError("bad_system_weights")

    fits: dict[str, FractionalFit] = {}
    designs: dict[str, np.ndarray] = {}
    names: dict[str, list[str]] = {}
    ys: dict[str, np.ndarray] = {}
    starts: dict[str, int] = {}
    beta_parts: list[np.ndarray] = []
    offset = 0
    for outcome in outcomes:
        y = frame[outcome].to_numpy(dtype=float)
        x, eq_names = equation_design(frame, controls_by_outcome[outcome], terms)
        fit = fit_fractional(x, y, weights=weights, max_iter=max_iter)
        if not fit.converged:
            raise ValueError(f"fractional_nonconvergence:{outcome}")
        fits[outcome] = fit
        designs[outcome] = x
        names[outcome] = eq_names
        ys[outcome] = y
        starts[outcome] = offset
        beta_parts.append(fit.beta)
        offset += len(fit.beta)

    beta = np.concatenate(beta_parts)
    out = {
        "fits": fits,
        "designs": designs,
        "names": names,
        "starts": starts,
        "beta": beta,
        "weights": weights,
        "n": n,
    }
    if not covariance:
        return out

    clusters = frame["province"].astype(str).to_numpy()
    groups = np.unique(clusters)
    g = len(groups)
    score_blocks: list[np.ndarray] = []
    for outcome in outcomes:
        x = designs[outcome]
        y = ys[outcome]
        fit = fits[outcome]
        w = np.ones(n) if weights is None else weights
        score_i = (w * (y - fit.mu))[:, None] * x
        score_g = np.vstack(
            [score_i[clusters == group].sum(axis=0) for group in groups]
        )
        p_eq = x.shape[1]
        correction = (g / max(g - 1, 1)) * ((n - 1) / max(n - p_eq, 1))
        score_g = score_g * np.sqrt(correction)
        score_blocks.append(score_g)

    scores = np.column_stack(score_blocks)
    meat = scores.T @ scores
    a_inv_blocks = [fits[outcome].xtwx_inv for outcome in outcomes]
    a_inv = _block_diag(a_inv_blocks)
    cov = a_inv @ meat @ a_inv
    cov = 0.5 * (cov + cov.T)
    out.update(
        {
            "cov": cov,
            "groups": groups,
            "g": g,
            "df": max(g - 1, 1),
            "condition_cov": float(np.linalg.cond(cov)),
        }
    )
    return out


def _block_diag(blocks: list[np.ndarray]) -> np.ndarray:
    total = sum(block.shape[0] for block in blocks)
    out = np.zeros((total, total), dtype=float)
    start = 0
    for block in blocks:
        stop = start + block.shape[0]
        out[start:stop, start:stop] = block
        start = stop
    return out


def coefficient_table(fit: dict, terms: list[str]) -> pd.DataFrame:
    rows = []
    df = fit["df"]
    for outcome in fit["fits"]:
        start = fit["starts"][outcome]
        for idx, name in enumerate(fit["names"][outcome]):
            global_idx = start + idx
            beta = float(fit["beta"][global_idx])
            se = float(np.sqrt(max(fit["cov"][global_idx, global_idx], 0)))
            p = float(2 * t_dist.sf(abs(beta / se), df)) if se > 0 else np.nan
            low = beta - float(t_dist.ppf(0.975, df)) * se
            high = beta + float(t_dist.ppf(0.975, df)) * se
            rows.append(
                {
                    "outcome": outcome,
                    "parameter": name,
                    "beta": beta,
                    "se": se,
                    "low": low,
                    "high": high,
                    "p": p,
                    "is_term": name in terms,
                }
            )
    return pd.DataFrame(rows)


def ame_table(fit: dict, terms: list[str]) -> pd.DataFrame:
    rows = []
    df = fit["df"]
    crit = float(t_dist.ppf(0.975, df))
    for outcome in fit["fits"]:
        eq = fit["fits"][outcome]
        x = fit["designs"][outcome]
        start = fit["starts"][outcome]
        p_eq = x.shape[1]
        cov_eq = fit["cov"][start : start + p_eq, start : start + p_eq]
        mean_pvar = float(np.mean(eq.pvar))
        mean_derivative = np.mean((eq.pvar * (1 - 2 * eq.mu))[:, None] * x, axis=0)
        for term in terms:
            if term not in fit["names"][outcome]:
                continue
            idx = fit["names"][outcome].index(term)
            beta = float(eq.beta[idx])
            grad = beta * mean_derivative
            grad[idx] += mean_pvar
            ame = beta * mean_pvar
            se = float(np.sqrt(max(grad @ cov_eq @ grad, 0)))
            p = float(2 * t_dist.sf(abs(ame / se), df)) if se > 0 else np.nan
            rows.append(
                {
                    "outcome": outcome,
                    "term": term,
                    "ame": ame,
                    "ame_pp_per_sd": 100 * ame,
                    "ame_se": se,
                    "ame_se_pp_per_sd": 100 * se,
                    "ame_low": ame - crit * se,
                    "ame_high": ame + crit * se,
                    "ame_low_pp_per_sd": 100 * (ame - crit * se),
                    "ame_high_pp_per_sd": 100 * (ame + crit * se),
                    "p_ame": p,
                }
            )
    return pd.DataFrame(rows)


def _joint_wald(
    beta: np.ndarray,
    cov: np.ndarray,
    indices: list[int],
    df_resid: int,
) -> dict:
    b = beta[indices]
    v = cov[np.ix_(indices, indices)]
    rank = int(np.linalg.matrix_rank(v))
    if rank == 0:
        return {
            "wald": np.nan,
            "df_num": 0,
            "rank": 0,
            "f": np.nan,
            "p": np.nan,
        }
    v_inv = np.linalg.pinv(v, rcond=1e-10)
    wald = float(b @ v_inv @ b)
    f_value = wald / rank
    p_value = float(f_dist.sf(f_value, rank, df_resid))
    return {
        "wald": wald,
        "df_num": rank,
        "rank": rank,
        "f": f_value,
        "p": p_value,
    }


def term_joint_tests(fit: dict, terms: list[str]) -> pd.DataFrame:
    rows = []
    for term in terms:
        indices = []
        outcomes = []
        for outcome in fit["fits"]:
            start = fit["starts"][outcome]
            p_eq = len(fit["names"][outcome])
            for idx, name in enumerate(fit["names"][outcome]):
                if name == term:
                    indices.append(start + idx)
                    outcomes.append(outcome)
        result = _joint_wald(fit["beta"], fit["cov"], indices, fit["df"])
        rows.append(
            {
                "term": term,
                "outcomes": "|".join(outcomes),
                "n_coefficients": len(indices),
                **result,
            }
        )
    return pd.DataFrame(rows)


def equation_omnibus_tests(fit: dict, terms: list[str]) -> pd.DataFrame:
    rows = []
    for outcome in fit["fits"]:
        start = fit["starts"][outcome]
        names = fit["names"][outcome]
        indices = [start + i for i, name in enumerate(names) if name in terms]
        result = _joint_wald(fit["beta"], fit["cov"], indices, fit["df"])
        rows.append({"outcome": outcome, "n_terms": len(indices), **result})
    return pd.DataFrame(rows)


def parameter_joint_test(
    fit: dict,
    outcome: str,
    parameters: list[str],
) -> dict:
    """Joint Wald test for one or more named coefficients in one equation."""

    start = fit["starts"][outcome]
    names = fit["names"][outcome]
    indices = [start + names.index(parameter) for parameter in parameters]
    return _joint_wald(fit["beta"], fit["cov"], indices, fit["df"])


def model_omnibus_test(fit: dict, terms: list[str]) -> dict:
    indices = []
    for outcome in fit["fits"]:
        start = fit["starts"][outcome]
        for idx, name in enumerate(fit["names"][outcome]):
            if name in terms:
                indices.append(start + idx)
    # The cluster-robust covariance is generated from G province score rows.
    # A joint test of more than G coefficients is not identified at full rank.
    if len(indices) > int(fit.get("g", 0)):
        return {
            "n_terms": len(indices),
            "wald": np.nan,
            "df_num": 0,
            "rank": 0,
            "f": np.nan,
            "p": np.nan,
            "overall_test_status": "not_estimable: coefficients exceed province clusters",
        }
    result = _joint_wald(fit["beta"], fit["cov"], indices, fit["df"])
    return {
        "n_terms": len(indices),
        **result,
        "overall_test_status": "estimated",
    }


def fit_metrics(
    frame: pd.DataFrame,
    outcomes: list[str],
    terms: list[str],
    controls_by_outcome: dict[str, list[str]],
    fit: dict,
    weights: np.ndarray | None = None,
) -> pd.DataFrame:
    rows = []
    for outcome in outcomes:
        eq = fit["fits"][outcome]
        y = frame[outcome].to_numpy(dtype=float)
        mu = eq.mu
        ctrl_x, _ = equation_design(frame, controls_by_outcome[outcome], [])
        null_fit = fit_fractional(ctrl_x, y, weights=weights)
        pseudo = 1 - eq.deviance / null_fit.deviance if null_fit.deviance > 0 else np.nan
        corr = float(np.corrcoef(y, mu)[0, 1]) if np.std(y) > 0 and np.std(mu) > 0 else np.nan
        rmse = float(np.sqrt(np.mean((y - mu) ** 2)))
        rows.append(
            {
                "outcome": outcome,
                "n": len(frame),
                "deviance": eq.deviance,
                "null_deviance": null_fit.deviance,
                "pseudo_R2": pseudo,
                "rmse": rmse,
                "corr_observed_predicted": corr,
                "mean_y": float(np.mean(y)),
                "mean_predicted": float(np.mean(mu)),
                "min_predicted": float(np.min(mu)),
                "max_predicted": float(np.max(mu)),
                "iterations": eq.iterations,
                "converged": eq.converged,
                "design_condition": eq.condition,
            }
        )
    return pd.DataFrame(rows)


def composition_diagnostics(
    fit: dict,
    roles: dict[str, list[str]],
) -> pd.DataFrame:
    rows = []
    for role, outcomes in roles.items():
        pred = np.column_stack([fit["fits"][outcome].mu for outcome in outcomes])
        sums = pred.sum(axis=1)
        deviations = sums - 1.0
        max_abs = float(np.max(np.abs(deviations)))
        rows.append(
            {
                "role": role,
                "outcomes": "|".join(outcomes),
                "n": len(sums),
                "min_sum": float(np.min(sums)),
                "max_sum": float(np.max(sums)),
                "mean_abs_deviation": float(np.mean(np.abs(deviations))),
                "p95_abs_deviation": float(np.quantile(np.abs(deviations), 0.95)),
                "max_abs_deviation": max_abs,
                "warning": max_abs > 0.02,
            }
        )
    return pd.DataFrame(rows)


def vif_table(frame: pd.DataFrame, terms: list[str]) -> pd.DataFrame:
    x = frame[terms].to_numpy(dtype=float)
    rows = []
    for idx, term in enumerate(terms):
        y = x[:, idx]
        z = np.delete(x, idx, axis=1)
        z = np.column_stack([np.ones(len(frame)), z])
        beta = np.linalg.lstsq(z, y, rcond=None)[0]
        residual = y - z @ beta
        total = float(np.sum((y - y.mean()) ** 2))
        r2 = 1 - float(np.sum(residual**2)) / total if total > 0 else np.nan
        vif = 1 / (1 - r2) if np.isfinite(r2) and r2 < 1 else np.inf
        rows.append({"term": term, "r2": r2, "vif": vif})
    return pd.DataFrame(rows)


def bh(values: pd.Series) -> np.ndarray:
    from statsmodels.stats.multitest import multipletests

    arr = np.asarray(values, dtype=float)
    out = np.full(len(arr), np.nan)
    mask = np.isfinite(arr)
    if mask.any():
        out[mask] = multipletests(arr[mask], method="fdr_bh")[1]
    return out


def build_sample(
    frame: pd.DataFrame,
    outcomes: list[str],
    terms: list[str],
    controls: list[str],
) -> tuple[pd.DataFrame, dict]:
    needed = list(dict.fromkeys(outcomes + terms + controls + ["block_id", "province", "city_id"]))
    missing = {col: int(frame[col].isna().sum()) for col in needed if col in frame}
    sample = frame.dropna(subset=needed).copy()
    sample = sample.sort_values("block_id").reset_index(drop=True)
    info = {
        "n_source": len(frame),
        "n_sample": len(sample),
        "n_excluded": len(frame) - len(sample),
        "provinces": int(sample["province"].nunique()),
        "cities": int(sample["city_id"].nunique()),
        "missing_counts": missing,
        "sample_block_ids": sample["block_id"].tolist(),
    }
    return sample, info

