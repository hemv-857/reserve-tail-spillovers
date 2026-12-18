"""Download daily market series. Tries FRED first, then Yahoo Finance, per config `series`.

Each series is saved to data/raw/auto/<name>.csv with columns: date, value, source, source_id.
If every source fails but a previous file exists, the previous file is kept and the event is logged
(offline-friendly). Every saved file is recorded in data/MANIFEST.csv.
"""
from __future__ import annotations

import argparse
import io
import time
from datetime import datetime, timezone

import pandas as pd
import requests

from src.utils import Paths, get_logger, get_paths, load_config, update_manifest

UA = {"User-Agent": "Mozilla/5.0 (research data client)"}


def fetch_fred(series_id: str, start: str, timeout: int = 20) -> pd.DataFrame:
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}&cosd={start}"
    r = requests.get(url, headers=UA, timeout=timeout)
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text))
    df.columns = ["date", "value"]
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df["date"] = pd.to_datetime(df["date"])
    return df.dropna()


def fetch_yahoo(symbol: str, start: str, timeout: int = 45) -> pd.DataFrame:
    """Daily closes from the Yahoo chart API. Dates are exchange-local trade dates."""
    p1 = int(pd.Timestamp(start, tz="UTC").timestamp())
    p2 = int(datetime.now(timezone.utc).timestamp()) + 86400
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{requests.utils.quote(symbol)}"
    r = requests.get(url, params={"period1": p1, "period2": p2, "interval": "1d"}, headers=UA, timeout=timeout)
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    offset = int(res["meta"].get("gmtoffset", 0))
    ts = pd.to_datetime(pd.Series(res["timestamp"]) + offset, unit="s")
    close = res["indicators"]["quote"][0]["close"]
    df = pd.DataFrame({"date": ts.dt.normalize(), "value": pd.to_numeric(pd.Series(close), errors="coerce")})
    df = df.dropna().drop_duplicates("date", keep="last").sort_values("date")
    # the last bar can be an intraday snapshot of the current session: drop today's date
    today = pd.Timestamp(datetime.now(timezone.utc).date())
    return df[df["date"] < today].reset_index(drop=True)


FETCHERS = {"fred": fetch_fred, "yahoo": fetch_yahoo}


def download_fed_weights(cfg: dict, paths: Paths) -> None:
    """India's weight (percent) in the Fed nominal broad dollar index, by year (H.10 weights table).

    DTWEXBGS includes the rupee, so part of its co-movement with DEXINUS is mechanical; these weights let the
    review checks strip INR's own share. Keeps the existing file if the page cannot be read.
    """
    log = get_logger("download", paths)
    spec = cfg.get("fed_weights")
    if not spec:
        return
    out = paths.raw_auto / spec["file"]
    try:
        r = requests.get(spec["url"], headers=UA, timeout=40)
        r.raise_for_status()
        t = pd.read_html(io.StringIO(r.text))[0]
        row = t[t.iloc[:, 0].astype(str).str.strip().str.lstrip("*") == "India"].iloc[0]
        df = pd.DataFrame({"year": [int(c) for c in t.columns[1:]],
                           "india_weight_pct": [float(row[c]) for c in t.columns[1:]]}).sort_values("year")
        df.to_csv(out, index=False)
        update_manifest(paths, "fed_broad_weights_india", out, "Federal Reserve H.10 broad index weights",
                        "year,india_weight_pct", f"{df.year.min()} to {df.year.max()}")
        log.info("fed weights: India %.3f%% (%d) to %.3f%% (%d)", df.india_weight_pct.iloc[0], df.year.iloc[0],
                 df.india_weight_pct.iloc[-1], df.year.iloc[-1])
    except Exception as exc:  # noqa: BLE001
        log.warning("fed weights: download failed (%s); %s", str(exc)[:160], "keeping existing file" if out.exists() else "no file")


def download_all(cfg: dict, paths: Paths, only: list[str] | None = None) -> dict[str, str]:
    log = get_logger("download", paths)
    start = cfg["sample"]["buffer_history_start"]
    used: dict[str, str] = {}
    for name, spec in cfg["series"].items():
        if only and name not in only:
            continue
        out = paths.raw_auto / f"{name}.csv"
        for src in spec.get("sources", []):
            try:
                t0 = time.time()
                df = FETCHERS[src["type"]](src["id"], start)
                if len(df) < 500:
                    raise ValueError(f"only {len(df)} rows")
                df["source"], df["source_id"] = src["type"], src["id"]
                df.to_csv(out, index=False, date_format="%Y-%m-%d")
                update_manifest(paths, name, out, f"{src['type']}:{src['id']}", "date,value,source,source_id",
                                f"{df['date'].min().date()} to {df['date'].max().date()}")
                log.info("%s: %s %s ok (%d rows, %.1fs)", name, src["type"], src["id"], len(df), time.time() - t0)
                used[name] = f"{src['type']}:{src['id']}"
                primary = spec["sources"][0]
                if src is not primary:
                    log.warning("%s: FALLBACK SOURCE USED (%s:%s instead of %s:%s); results will differ from the "
                                "committed ones", name, src["type"], src["id"], primary["type"], primary["id"])
                break
            except Exception as exc:  # noqa: BLE001 - every failure is logged and the next source tried
                log.warning("%s: %s %s failed: %s", name, src["type"], src["id"], str(exc)[:160])
        else:
            if out.exists():
                log.warning("%s: all sources failed; keeping existing %s", name, out.name)
                used[name] = "cached"
            elif spec.get("sources"):
                log.error("%s: no source available and no cached file", name)
    if not only:
        download_fed_weights(cfg, paths)
    return used


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--weights", action="store_true", help="also fetch the Fed broad-index weights")
    args = ap.parse_args()
    cfg = load_config()
    download_all(cfg, get_paths(cfg), args.only)
    if args.weights and args.only:
        download_fed_weights(cfg, get_paths(cfg))


if __name__ == "__main__":
    main()
