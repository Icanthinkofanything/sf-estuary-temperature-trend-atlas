from __future__ import annotations

import numpy as np
import pandas as pd


def normalize_units(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.copy()
    is_f = out["unit"].str.contains("deg F", case=False, na=False)
    out.loc[is_f, "temp_c"] = (out.loc[is_f, "value"] - 32.0) * (5.0 / 9.0)
    out.loc[~is_f, "temp_c"] = out.loc[~is_f, "value"]
    return out


def apply_qc(frame: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    out = normalize_units(frame)
    out = out[(out["temp_c"] >= cfg["plausible_c_min"]) & (out["temp_c"] <= cfg["plausible_c_max"])].copy()
    out["year"] = out["date"].dt.year
    out["month"] = out["date"].dt.month
    out = out.drop_duplicates(["site_no", "date"])
    return out.sort_values(["site_no", "date"]).reset_index(drop=True)


def annual_metrics(frame: pd.DataFrame, hot_threshold_c: float, min_days_per_year: int) -> pd.DataFrame:
    grouped = frame.groupby(["site_no", "year"], as_index=False).agg(
        n_days=("temp_c", "count"),
        mean_temp_c=("temp_c", "mean"),
        p95_temp_c=("temp_c", lambda s: float(np.nanpercentile(s, 95))),
        hot_days=("temp_c", lambda s: int((s > hot_threshold_c).sum())),
    )
    grouped = grouped[grouped["n_days"] >= min_days_per_year].copy()
    return grouped.sort_values(["site_no", "year"]).reset_index(drop=True)


def season_label(month: int) -> str:
    if month in (12, 1, 2):
        return "DJF"
    if month in (3, 4, 5):
        return "MAM"
    if month in (6, 7, 8):
        return "JJA"
    return "SON"


def seasonal_metrics(frame: pd.DataFrame, min_days_per_year: int) -> pd.DataFrame:
    out = frame.copy()
    out["season"] = out["month"].map(season_label)
    seasonal = out.groupby(["site_no", "year", "season"], as_index=False).agg(
        n_days=("temp_c", "count"),
        mean_temp_c=("temp_c", "mean"),
        p95_temp_c=("temp_c", lambda s: float(np.nanpercentile(s, 95))),
    )
    min_days_per_season = max(30, int(min_days_per_year / 4))
    seasonal = seasonal[seasonal["n_days"] >= min_days_per_season].copy()
    return seasonal.sort_values(["site_no", "season", "year"]).reset_index(drop=True)
