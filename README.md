# Upper SF Estuary Water Temperature Warming (Station Trend Atlas)

Goal: a one-page research-style brief (Markdown) with 2–3 high-quality visuals (including a map) using public long-record station data.

## Outputs
- `report.md`
- `figures/01_map_trend.png` (map: station warming rate)
- `figures/02_timeseries_hero.png` (one long-record station)
- `figures/03_trend_dotplot.png` (all stations, slope + CI)

## Quickstart
1. Create/activate the env (you already have `geodata`):
   - `conda activate geodata`
2. Run the full pipeline:
   - `python -m src.run_all`

## Data Sources
- USGS NWIS Water Services (parameter code `00010` = water temperature)
- Optional: CA DWR CDEC (not yet wired in this scaffold)

## Notes
- First run downloads and caches station metadata + daily values.
- Edit `config.yml` to change the bounding box, time range, and thresholds.
