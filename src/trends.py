from __future__ import annotations

import numpy as np
import pandas as pd


def theil_sen_slope(x: np.ndarray, y: np.ndarray) -> float:
    slopes: list[float] = []
    for i in range(len(x)):
        for j in range(i + 1, len(x)):
            dx = x[j] - x[i]
            if dx != 0:
                slopes.append((y[j] - y[i]) / dx)
    if not slopes:
        return float("nan")
    return float(np.median(slopes))


def bootstrap_ci(x: np.ndarray, y: np.ndarray, n_boot: int = 1000, seed: int = 42) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    slopes = []
    idxs = np.arange(len(x))
    for _ in range(n_boot):
        sample = rng.choice(idxs, size=len(idxs), replace=True)
        xs = x[sample]
        ys = y[sample]
        order = np.argsort(xs)
        xs = xs[order]
        ys = ys[order]
        slope = theil_sen_slope(xs, ys)
        if np.isfinite(slope):
            slopes.append(slope)
    if not slopes:
        return float("nan"), float("nan")
    lower = float(np.percentile(slopes, 2.5))
    upper = float(np.percentile(slopes, 97.5))
    return lower, upper


def station_trends(annual: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict] = []
    for site_no, grp in annual.groupby("site_no"):
        if len(grp) < 10:
            continue
        x = grp["year"].to_numpy(dtype=float)
        y = grp["mean_temp_c"].to_numpy(dtype=float)
        slope_per_year = theil_sen_slope(x, y)
        lo, hi = bootstrap_ci(x, y, n_boot=700)
        rows.append(
            {
                "site_no": site_no,
                "n_years": int(len(grp)),
                "start_year": int(grp["year"].min()),
                "end_year": int(grp["year"].max()),
                "slope_c_per_decade": slope_per_year * 10.0,
                "slope_ci_low": lo * 10.0 if np.isfinite(lo) else np.nan,
                "slope_ci_high": hi * 10.0 if np.isfinite(hi) else np.nan,
            }
        )
    return pd.DataFrame(rows).sort_values("slope_c_per_decade", ascending=False).reset_index(drop=True)


def seasonal_trends(seasonal: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict] = []
    for (site_no, season), grp in seasonal.groupby(["site_no", "season"]):
        if len(grp) < 10:
            continue
        x = grp["year"].to_numpy(dtype=float)
        y = grp["mean_temp_c"].to_numpy(dtype=float)
        slope_per_year = theil_sen_slope(x, y)
        lo, hi = bootstrap_ci(x, y, n_boot=500)
        rows.append(
            {
                "site_no": site_no,
                "season": season,
                "n_years": int(len(grp)),
                "slope_c_per_decade": slope_per_year * 10.0,
                "slope_ci_low": lo * 10.0 if np.isfinite(lo) else np.nan,
                "slope_ci_high": hi * 10.0 if np.isfinite(hi) else np.nan,
            }
        )
    return pd.DataFrame(rows).reset_index(drop=True)
