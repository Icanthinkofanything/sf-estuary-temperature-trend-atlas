from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.lib.config import load_config
from src.plots import ensure_figures_dir, make_hero_timeseries, make_map, make_trend_dotplot
from src.processing import annual_metrics, apply_qc, seasonal_metrics
from src.trends import seasonal_trends, station_trends
from src.usgs import BBox, fetch_daily_values, fetch_sites


def choose_hero_station(annual: pd.DataFrame, preferred: str) -> str:
    if preferred and preferred in set(annual["site_no"]):
        return preferred
    counts = annual.groupby("site_no", as_index=False)["year"].count().sort_values("year", ascending=False)
    if counts.empty:
        raise RuntimeError("No annual station metrics were generated. Check configuration or data availability.")
    return str(counts.iloc[0]["site_no"])


def update_report(trend: pd.DataFrame, hero_station: str, report_path: Path) -> None:
    fastest = trend.iloc[0]
    median = trend["slope_c_per_decade"].median()
    warm_count = int((trend["slope_c_per_decade"] > 0).sum())
    total = int(len(trend))
    bullets = [
        f"- Fastest-warming station: `{fastest['site_no']}` at {fastest['slope_c_per_decade']:.2f} C/decade.",
        f"- Median station trend is {median:.2f} C/decade across {total} stations.",
        f"- {warm_count} of {total} stations show positive long-term annual warming trends.",
        f"- Hero station for time series: `{hero_station}`.",
    ]
    try:
        text = report_path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        text = report_path.read_text(encoding="cp1252")
    text = text.replace("Key takeaways:\n- \n", "Key takeaways:\n" + "\n".join(bullets[:2]) + "\n", 1)
    text = text.replace("Key takeaways:\n- \n", "Key takeaways:\n" + bullets[3] + "\n", 1)
    text = text.replace("Key takeaways:\n- \n", "Key takeaways:\n" + "\n".join(bullets[1:3]) + "\n", 1)
    report_path.write_text(text, encoding="utf-8")


def main() -> None:
    cfg = load_config()
    bbox = BBox(**cfg["geo"]["bbox"])
    start_year = int(cfg["project"]["start_year"])
    end_year = int(cfg["project"]["end_year"])
    start_date = f"{start_year}-01-01"
    end_date = f"{end_year}-12-31"

    stations = fetch_sites(bbox=bbox, parameter_cd=cfg["usgs"]["parameter_cd"])
    if stations.empty:
        raise RuntimeError("No USGS stations found in configured bounding box.")

    daily_raw = fetch_daily_values(
        site_ids=stations["site_no"].tolist(),
        start_date=start_date,
        end_date=end_date,
        parameter_cd=cfg["usgs"]["parameter_cd"],
        statistic_cd=cfg["usgs"]["statistic_cd"],
    )
    if daily_raw.empty:
        raise RuntimeError("No USGS daily values returned for configured stations/time range.")

    daily = apply_qc(daily_raw, cfg=cfg["qc"])
    annual = annual_metrics(
        daily,
        hot_threshold_c=float(cfg["metrics"]["hot_threshold_c"]),
        min_days_per_year=int(cfg["qc"]["min_days_per_year"]),
    )
    seasonal = seasonal_metrics(daily, min_days_per_year=int(cfg["qc"]["min_days_per_year"]))

    trend = station_trends(annual)
    season_trend = seasonal_trends(seasonal)
    if trend.empty:
        raise RuntimeError("No station trends were computed after QC filters.")

    out_data = Path("data")
    out_data.mkdir(parents=True, exist_ok=True)
    stations.to_csv(out_data / "stations.csv", index=False)
    daily.to_parquet(out_data / "daily_qc.parquet", index=False)
    annual.to_csv(out_data / "annual_metrics.csv", index=False)
    seasonal.to_csv(out_data / "seasonal_metrics.csv", index=False)
    trend.to_csv(out_data / "station_trends_annual.csv", index=False)
    season_trend.to_csv(out_data / "station_trends_seasonal.csv", index=False)

    fig_dir = ensure_figures_dir("figures")
    hero_station = choose_hero_station(annual, cfg["viz"].get("hero_station_id", ""))
    make_map(
        stations=stations,
        trend=trend,
        bbox=cfg["geo"]["bbox"],
        cmap=cfg["viz"].get("cmap", "viridis"),
        output=fig_dir / "01_map_trend.png",
    )
    make_hero_timeseries(daily=daily, hero_station=hero_station, output=fig_dir / "02_timeseries_hero.png")
    make_trend_dotplot(stations=stations, trend=trend, output=fig_dir / "03_trend_dotplot.png")

    update_report(trend=trend, hero_station=hero_station, report_path=Path("report.md"))
    print("Pipeline complete. Outputs written to data/ and figures/.")


if __name__ == "__main__":
    main()
