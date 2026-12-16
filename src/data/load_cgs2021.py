"""Chatziantoniou, Gabauer and Stenfors (2021) interest-rate-swap data, as distributed in the R package
ConnectednessApproach (dataset ``cgs2021``): daily changes in 1-year swap rates for USD, EUR, GBP and JPY.

The package tarball is downloaded from CRAN at a pinned version, its SHA-256 is recorded, and the .rda file is
read with the ``rdata`` package. The CSV is written to data/raw/auto/cgs2021.csv (not redistributed in the
repository: it is the package authors' data, originally from Bloomberg).
"""
from __future__ import annotations

import hashlib
import io
import tarfile
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

VERSION = "1.0.4"
URL = f"https://cran.r-project.org/src/contrib/ConnectednessApproach_{VERSION}.tar.gz"
ARCHIVE_URL = f"https://cran.r-project.org/src/contrib/Archive/ConnectednessApproach/ConnectednessApproach_{VERSION}.tar.gz"
MEMBER = "ConnectednessApproach/data/cgs2021.rda"


def _download() -> bytes:
    for url in (URL, ARCHIVE_URL):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except Exception:  # noqa: BLE001 - try the archive location next
            continue
    raise RuntimeError(f"could not download ConnectednessApproach {VERSION} from CRAN")


def _zoo_index(parsed) -> np.ndarray:
    """The zoo 'index' attribute (days since 1970-01-01), which rdata's converter drops."""
    a = parsed.object.value[0].attributes
    while a is not None and getattr(a, "value", None):
        tag = a.tag.value.value if a.tag is not None and a.tag.value is not None else None
        if tag == b"index":
            return np.asarray(a.value[0].value, float)
        a = a.value[1] if len(a.value) > 1 else None
    raise ValueError("zoo index not found in cgs2021.rda")


def load(raw_dir: Path) -> tuple[pd.DataFrame, dict]:
    import rdata

    out = raw_dir / "cgs2021.csv"
    blob = _download()
    sha = hashlib.sha256(blob).hexdigest()
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tf:
        rda = tf.extractfile(MEMBER).read()
    tmp = raw_dir / "_cgs2021.rda"
    tmp.write_bytes(rda)
    try:
        parsed = rdata.parser.parse_file(tmp)
        arr = rdata.conversion.convert(parsed)["cgs2021"]
        dates = pd.to_datetime(_zoo_index(parsed), unit="D")
    finally:
        tmp.unlink(missing_ok=True)
    df = pd.DataFrame(np.asarray(arr, float), index=dates, columns=[str(c) for c in arr.coords["dim_1"].values])
    df.index.name = "date"
    df.to_csv(out)
    meta = {"source": f"CRAN ConnectednessApproach {VERSION}, data(cgs2021)", "url": URL, "tarball_sha256": sha,
            "rows": len(df), "start": str(df.index[0].date()), "end": str(df.index[-1].date())}
    return df, meta


def record(paths, meta: dict) -> None:
    """Write the cgs2021 row of data/MANIFEST.csv (the CSV hash plus the pinned tarball's hash)."""
    from src.utils import update_manifest
    update_manifest(paths, "cgs2021", paths.raw_auto / "cgs2021.csv",
                    f"CRAN ConnectednessApproach {VERSION} data(cgs2021); {URL}", "date,USD1Y,EUR1Y,GBP1Y,JPY1Y",
                    f"{meta['start']} to {meta['end']}; tarball sha256 {meta['tarball_sha256']}; not redistributed")


if __name__ == "__main__":
    import json
    root = Path(__file__).resolve().parents[2]
    d, m = load(root / "data" / "raw" / "auto")
    from src.utils import get_paths, load_config
    record(get_paths(load_config()), m)
    print(json.dumps(m, indent=2))
    print(d.describe().T)
