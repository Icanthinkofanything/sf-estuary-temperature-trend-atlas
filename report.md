# Warming In The Upper San Francisco Estuary (Station Trend Atlas)

## Question
How have water temperatures changed across the upper San Francisco Estuary over the last ~50 years, and where is warming fastest?

## Data
- **Stations:** long-running monitoring stations within an approximate SF Bay-Delta bounding box.
- **Water temperature:** USGS NWIS Water Services (daily values; parameter `00010`).
- **Time span:** configurable in `config.yml` (default: 1970-2025).

## Methods (brief)
- QA/QC: unit harmonization, plausible-value filtering, and minimum annual coverage.
- Annual and seasonal metrics per station: mean, 95th percentile, and days above a threshold.
- Trends: robust linear trend (Theil-Sen) with bootstrap confidence intervals.

## Results
![Station Warming Map](figures/01_map_trend.png)

Key takeaways:
- Fastest-warming station: `11274550` at 0.24 C/decade.
- Median station trend is 0.07 C/decade across 7 stations.

![Hero Station Time Series](figures/02_timeseries_hero.png)

Key takeaways:
- Hero station for time series: `11447650`.

![Station Trend Comparison](figures/03_trend_dotplot.png)

Key takeaways:
- Median station trend is 0.07 C/decade across 7 stations.
- 5 of 7 stations show positive long-term annual warming trends.

## Limitations
- Station coverage and sensor changes can bias long-term trends.
- Daily values may not capture sub-daily extremes.
- This is a trend analysis, not a causal attribution.

## Reproducibility
- Run: `python -m src.run_all`
- Config: `config.yml`
