"""Download official buffer inputs through public APIs.

- IMF IRFCL (India): official reserve assets; forward/futures short and long positions (monthly).
- IMF IMTS (India): imports CIF from the world (monthly).
- World Bank / IMF QEDS (India, SDDS): short-term gross external debt, original maturity (quarterly).

Outputs (data/raw/auto/): irfcl_india.csv, imports_monthly.csv, short_term_ext_debt.csv, all in USD bn,
with reference periods; publication-date handling happens in src/features/buffers.py.
"""
from __future__ import annotations

import io

import pandas as pd
import requests

from src.utils import Paths, get_logger, get_paths, load_config, update_manifest

CSV_ACCEPT = {"Accept": "application/vnd.sdmx.data+csv;version=1.0.0", "User-Agent": "research data client"}


def _imf_csv(url: str) -> pd.DataFrame:
    r = requests.get(url, headers=CSV_ACCEPT, timeout=180)
    r.raise_for_status()
    return pd.read_csv(io.StringIO(r.text), low_memory=False)


def _month_end(period: pd.Series) -> pd.Series:
    """'2026-M10' -> 2026-10-31."""
    return pd.to_datetime(period.str.replace("-M", "-", regex=False), format="%Y-%m") + pd.offsets.MonthEnd(0)


def download_irfcl(cfg: dict, paths: Paths) -> pd.DataFrame:
    spec = cfg["buffers_sources"]["irfcl"]
    raw = _imf_csv(spec["url"])
    raw = raw[(raw["COUNTRY"] == "IND") & (raw["FREQUENCY"] == "M")]
    items = {spec["reserves_item"]: "reserves_usd_bn", spec["fwd_short_item"]: "fwd_short_usd_bn",
             spec["fwd_long_item"]: "fwd_long_usd_bn"}
    sub = raw[raw["INDICATOR"].isin(items)].copy()
    sub["month_end"] = _month_end(sub["TIME_PERIOD"])
    sub["value"] = pd.to_numeric(sub["OBS_VALUE"], errors="coerce") / 1e9  # API returns USD units
    wide = sub.pivot_table(index="month_end", columns="INDICATOR", values="value", aggfunc="last").rename(columns=items)
    wide = wide.reset_index().sort_values("month_end")
    out = paths.raw_auto / "irfcl_india.csv"
    wide.to_csv(out, index=False, date_format="%Y-%m-%d")
    update_manifest(paths, "irfcl_india", out, "IMF IRFCL API (" + ",".join(items) + ")",
                    "month_end,reserves_usd_bn,fwd_short_usd_bn,fwd_long_usd_bn",
                    f"{wide['month_end'].min().date()} to {wide['month_end'].max().date()}")
    return wide


def download_imports(cfg: dict, paths: Paths) -> pd.DataFrame:
    raw = _imf_csv(cfg["buffers_sources"]["imts"]["url"])
    raw = raw[(raw["COUNTRY"] == "IND") & (raw["INDICATOR"] == "MG_CIF_USD") & (raw["COUNTERPART_COUNTRY"] == "G001")]
    df = pd.DataFrame({"month": _month_end(raw["TIME_PERIOD"]),
                       "imports_usd_bn": pd.to_numeric(raw["OBS_VALUE"], errors="coerce") / 1e9})
    df = df.dropna().drop_duplicates("month").sort_values("month")
    out = paths.raw_auto / "imports_monthly.csv"
    df.to_csv(out, index=False, date_format="%Y-%m-%d")
    update_manifest(paths, "imports_monthly", out, "IMF IMTS API (IND.MG_CIF_USD.G001.M)", "month,imports_usd_bn",
                    f"{df['month'].min().date()} to {df['month'].max().date()}")
    return df


def download_std(cfg: dict, paths: Paths) -> pd.DataFrame:
    r = requests.get(cfg["buffers_sources"]["qeds"]["url"], timeout=120)
    r.raise_for_status()
    rows = r.json()[1]
    df = pd.DataFrame({"quarter": [x["date"] for x in rows], "v": [x["value"] for x in rows]}).dropna()
    df["quarter_end"] = pd.PeriodIndex(df["quarter"].str.replace("Q", "-Q"), freq="Q").to_timestamp(how="end").normalize()
    df["std_usd_bn"] = df["v"].astype(float) / 1e9
    df = df[["quarter_end", "std_usd_bn"]].sort_values("quarter_end")
    out = paths.raw_auto / "short_term_ext_debt.csv"
    df.to_csv(out, index=False, date_format="%Y-%m-%d")
    update_manifest(paths, "short_term_ext_debt", out, "World Bank QEDS SDDS API (DT.DOD.DSTC.CD.US, IND)",
                    "quarter_end,std_usd_bn", f"{df['quarter_end'].min().date()} to {df['quarter_end'].max().date()}")
    return df


def download_all(cfg: dict, paths: Paths) -> None:
    log = get_logger("download", paths)
    for name, fn, file in (("irfcl", download_irfcl, "irfcl_india.csv"), ("imts", download_imports, "imports_monthly.csv"),
                           ("qeds", download_std, "short_term_ext_debt.csv")):
        try:
            df = fn(cfg, paths)
            log.info("%s ok: %d rows", name, len(df))
        except Exception as exc:  # noqa: BLE001
            if (paths.raw_auto / file).exists():
                log.warning("%s failed (%s); keeping cached %s", name, str(exc)[:160], file)
            else:
                log.error("%s failed and no cached file: %s", name, str(exc)[:160])


if __name__ == "__main__":
    c = load_config()
    download_all(c, get_paths(c))
