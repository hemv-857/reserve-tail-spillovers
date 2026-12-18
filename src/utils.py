"""Shared helpers: configuration, paths, logging, seeds and the data manifest."""
from __future__ import annotations

import hashlib
import logging
import platform
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    """Read config/config.yaml (or a given path)."""
    path = Path(path) if path else ROOT / "config" / "config.yaml"
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


@dataclass(frozen=True)
class Paths:
    """Resolved directories. Synthetic mode keeps every artefact apart from real results."""

    raw_auto: Path
    raw_manual: Path
    interim: Path
    processed: Path
    manifest: Path
    tables: Path
    figures: Path
    logs: Path
    cache: Path
    paper_tables: Path
    paper_figures: Path
    synthetic: bool

    def ensure(self) -> "Paths":
        for p in (self.raw_auto, self.raw_manual, self.interim, self.processed, self.tables,
                  self.figures, self.logs, self.cache, self.paper_tables, self.paper_figures):
            p.mkdir(parents=True, exist_ok=True)
        return self


def get_paths(cfg: dict[str, Any], synthetic: bool = False) -> Paths:
    p = cfg["paths"]
    if synthetic:
        base = ROOT / p["synthetic"]
        res = ROOT / "results" / "synthetic"
        return Paths(base / "auto", base / "manual", base / "interim", base / "processed",
                     base / "MANIFEST.csv", res / "tables", res / "figures", res / "logs",
                     res / "cache", res / "paper_tables", res / "paper_figures", True).ensure()
    return Paths(ROOT / p["raw_auto"], ROOT / p["raw_manual"], ROOT / p["interim"], ROOT / p["processed"],
                 ROOT / p["manifest"], ROOT / p["tables"], ROOT / p["figures"], ROOT / p["logs"],
                 ROOT / p["cache"], ROOT / p["paper_tables"], ROOT / p["paper_figures"], False).ensure()


def get_logger(name: str, paths: Paths | None = None) -> logging.Logger:
    """Logger writing to stdout and results/logs/pipeline.log."""
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s", "%Y-%m-%d %H:%M:%S")
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    logger.addHandler(sh)
    if paths is not None:
        fh = logging.FileHandler(paths.logs / "pipeline.log", encoding="utf-8")
        fh.setFormatter(fmt)
        logger.addHandler(fh)
    logger.propagate = False
    return logger


def log_environment(logger: logging.Logger) -> None:
    import joblib, matplotlib, scipy, statsmodels  # noqa: E401
    logger.info("python %s | numpy %s | pandas %s | scipy %s | statsmodels %s | joblib %s | matplotlib %s | %s",
                platform.python_version(), np.__version__, pd.__version__, scipy.__version__,
                statsmodels.__version__, joblib.__version__, matplotlib.__version__, platform.platform())


def rng(cfg: dict[str, Any], offset: int = 0) -> np.random.Generator:
    return np.random.default_rng(int(cfg["seed"]) + offset)


def file_sha256(path: Path) -> str:
    """SHA-256 of a raw text file with line endings normalised to LF, so the hash is the same on Windows
    (where pandas writes CRLF) and on Linux/macOS or in a git checkout (LF)."""
    with open(path, "rb") as fh:
        data = fh.read()
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def update_manifest(paths: Paths, name: str, file: Path, source: str, schema: str, note: str = "") -> None:
    """Add or replace one row of data/MANIFEST.csv (source, retrieval time, hash, schema)."""
    row = {
        "name": name,
        "file": str(file.relative_to(ROOT)).replace("\\", "/"),
        "source": source,
        "retrieved_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
        "sha256": file_sha256(file),
        "rows": sum(1 for _ in open(file, encoding="utf-8")) - 1,
        "schema": schema,
        "note": note,
    }
    if paths.manifest.exists():
        m = pd.read_csv(paths.manifest, dtype=str)
        m = m[m["name"] != name]
        m = pd.concat([m, pd.DataFrame([row]).astype(str)], ignore_index=True)
    else:
        m = pd.DataFrame([row])
    m.sort_values("name").to_csv(paths.manifest, index=False, lineterminator="\n")


def holm(pvals: list[float] | np.ndarray) -> np.ndarray:
    """Holm step-down adjusted p-values (NaNs are ignored and returned as NaN)."""
    p = np.asarray(pvals, dtype=float)
    out = np.full_like(p, np.nan)
    ok = ~np.isnan(p)
    q = p[ok]
    m = len(q)
    if m == 0:
        return out
    order = np.argsort(q)
    adj = np.empty(m)
    running = 0.0
    for rank, idx in enumerate(order):
        running = max(running, (m - rank) * q[idx])
        adj[idx] = min(1.0, running)
    out[ok] = adj
    return out
