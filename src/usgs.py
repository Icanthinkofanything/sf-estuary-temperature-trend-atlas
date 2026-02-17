from __future__ import annotations

from dataclasses import dataclass
from io import StringIO
from typing import Iterable

import pandas as pd

from src.lib.http import http_get


SITE_URL = "https://waterservices.usgs.gov/nwis/site/"
DV_URL = "https://waterservices.usgs.gov/nwis/dv/"


@dataclass(frozen=True)
class BBox:
    west: float
    south: float
    east: float
    north: float

    def to_query(self) -> str:
        return f"{self.west},{self.south},{self.east},{self.north}"


def fetch_sites(bbox: BBox, parameter_cd: str) -> pd.DataFrame:
    params = {
        "format": "rdb",
        "bBox": bbox.to_query(),
        "siteType": "ST",
        "hasDataTypeCd": "dv",
        "parameterCd": parameter_cd,
        "siteStatus": "all",
    }
    resp = http_get(SITE_URL, params=params, timeout_s=60)
    text = "\n".join(line for line in resp.text.splitlines() if not line.startswith("#"))
    frame = pd.read_csv(StringIO(text), sep="\t", dtype=str)
    if "agency_cd" in frame.columns:
        frame = frame[frame["agency_cd"] == "USGS"]
    keep = [
        "site_no",
        "station_nm",
        "dec_lat_va",
        "dec_long_va",
        "huc_cd",
    ]
    frame = frame[[column for column in keep if column in frame.columns]].copy()
    frame["dec_lat_va"] = pd.to_numeric(frame["dec_lat_va"], errors="coerce")
    frame["dec_long_va"] = pd.to_numeric(frame["dec_long_va"], errors="coerce")
    frame = frame.dropna(subset=["site_no", "dec_lat_va", "dec_long_va"]).drop_duplicates("site_no")
    return frame.reset_index(drop=True)


def batched(items: list[str], n: int) -> Iterable[list[str]]:
    for idx in range(0, len(items), n):
        yield items[idx : idx + n]


def fetch_daily_values(
    site_ids: list[str],
    start_date: str,
    end_date: str,
    parameter_cd: str,
    statistic_cd: str,
) -> pd.DataFrame:
    records: list[dict] = []
    for chunk in batched(site_ids, 25):
        params = {
            "format": "json",
            "sites": ",".join(chunk),
            "startDT": start_date,
            "endDT": end_date,
            "parameterCd": parameter_cd,
            "statCd": statistic_cd,
            "siteStatus": "all",
        }
        payload = http_get(DV_URL, params=params, timeout_s=120).json()
        series = payload.get("value", {}).get("timeSeries", [])
        for item in series:
            source = item.get("sourceInfo", {})
            site_code = source.get("siteCode", [{}])[0].get("value")
            variable = item.get("variable", {})
            unit = variable.get("unit", {}).get("unitCode", "")
            for point in item.get("values", [{}])[0].get("value", []):
                records.append(
                    {
                        "site_no": site_code,
                        "date": point.get("dateTime", "")[:10],
                        "value": point.get("value"),
                        "qualifiers": ",".join(point.get("qualifiers", [])),
                        "unit": unit,
                    }
                )
    frame = pd.DataFrame.from_records(records)
    if frame.empty:
        return frame
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    frame["value"] = pd.to_numeric(frame["value"], errors="coerce")
    frame = frame.dropna(subset=["site_no", "date", "value"]).sort_values(["site_no", "date"])
    return frame.reset_index(drop=True)
