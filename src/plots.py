from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def ensure_figures_dir(path: str = "figures") -> Path:
    out = Path(path)
    out.mkdir(parents=True, exist_ok=True)
    return out


def make_map(stations: pd.DataFrame, trend: pd.DataFrame, bbox: dict, cmap: str, output: Path) -> None:
    merged = stations.merge(trend, on="site_no", how="inner")
    fig, ax = plt.subplots(figsize=(9, 6))
    scatter = ax.scatter(
        merged["dec_long_va"],
        merged["dec_lat_va"],
        c=merged["slope_c_per_decade"],
        s=np.clip(merged["n_years"] * 5, 40, 300),
        cmap=cmap,
        alpha=0.9,
        edgecolor="black",
        linewidth=0.4,
    )
    ax.set_xlim(bbox["west"], bbox["east"])
    ax.set_ylim(bbox["south"], bbox["north"])
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_title("Water Temperature Trend by Station (C/decade)")
    cbar = fig.colorbar(scatter, ax=ax)
    cbar.set_label("Trend (C/decade)")
    ax.grid(alpha=0.2)
    fig.tight_layout()
    fig.savefig(output, dpi=200)
    plt.close(fig)


def make_hero_timeseries(daily: pd.DataFrame, hero_station: str, output: Path) -> None:
    sub = daily[daily["site_no"] == hero_station].copy()
    monthly = (
        sub.set_index("date")["temp_c"]
        .resample("MS")
        .mean()
        .rename("monthly_mean")
        .reset_index()
    )
    monthly["smooth"] = monthly["monthly_mean"].rolling(12, min_periods=6).mean()
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.plot(monthly["date"], monthly["monthly_mean"], color="#7aa6c2", alpha=0.5, linewidth=1)
    ax.plot(monthly["date"], monthly["smooth"], color="#0a3d62", linewidth=2)
    ax.set_title(f"Hero Station {hero_station}: Monthly Water Temperature")
    ax.set_ylabel("Temperature (C)")
    ax.set_xlabel("Date")
    ax.grid(alpha=0.2)
    fig.tight_layout()
    fig.savefig(output, dpi=200)
    plt.close(fig)


def make_trend_dotplot(stations: pd.DataFrame, trend: pd.DataFrame, output: Path) -> None:
    merged = trend.merge(stations[["site_no", "station_nm"]], on="site_no", how="left")
    merged = merged.sort_values("slope_c_per_decade", ascending=True)
    y = np.arange(len(merged))

    fig, ax = plt.subplots(figsize=(10, max(5, len(merged) * 0.28)))
    ax.hlines(y, merged["slope_ci_low"], merged["slope_ci_high"], color="#7f8c8d", linewidth=1.5)
    ax.scatter(merged["slope_c_per_decade"], y, color="#1b6ca8", s=26)
    ax.axvline(0, color="black", linewidth=1)
    ax.set_yticks(y)
    ax.set_yticklabels(merged["station_nm"].fillna(merged["site_no"]))
    ax.set_xlabel("Trend (C/decade)")
    ax.set_title("Station Warming Rates with 95% Bootstrap CI")
    ax.grid(axis="x", alpha=0.2)
    fig.tight_layout()
    fig.savefig(output, dpi=200)
    plt.close(fig)
