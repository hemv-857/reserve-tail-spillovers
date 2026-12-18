"""One command to rebuild everything: python run_all.py [stage ...] [--synthetic] [--fast] [--offline].

Stages (default: all, in order): tests data build analysis robustness figures tables paper
  tests      pytest -q (must pass before results are produced)
  data       download market series (FRED -> Yahoo fallback) and official buffer inputs (IMF, World Bank)
  build      aligned daily / same-day / weekly datasets
  analysis   descriptives, RQ1 (P1), RQ2-3 (P2, P3), RQ4 (P4), episodes
  robustness Plan 5.8 checks (quantile regressions and rolling connectedness)
  review     post-hoc checks added after external review (dollar index, null bounds, trend, reserve figures)
  centring   journal version: offset term in uncentred quantile connectedness (closed form, Monte Carlo, application)
  extensions journal version: bootstrap bias correction, tail-only dependence, CGS (2021) re-analysis, rankings,
             larger and weekly systems
  figures    conference Figures 1-6 and journal Figures 1-5 (fig7-fig11)
  tables     conference Tables 1-7 + macros.tex (journal tables and macros: python -m src.paper_numbers_journal)
  paper      pdflatex + bibtex of paper/main.tex -> paper/Varshney_Sharma_2026_Reserves_Tail_Spillovers_India.pdf
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time

from src.utils import ROOT, get_logger, get_paths, load_config, log_environment

STAGES = ["tests", "data", "build", "analysis", "robustness", "review", "centring", "extensions", "figures", "tables",
          "paper"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stages", nargs="*", default=STAGES)
    ap.add_argument("--synthetic", action="store_true", help="run on generated data with the real schemas")
    ap.add_argument("--fast", action="store_true", help="few bootstrap reps (smoke test only)")
    ap.add_argument("--offline", action="store_true", help="skip downloads; use cached raw files")
    args = ap.parse_args()
    stages = [s for s in STAGES if s in (args.stages or STAGES)]

    cfg = load_config()
    if args.synthetic:
        from src.data.synthetic import synthetic_config
        cfg = synthetic_config(cfg)
    if args.fast:
        cfg["bootstrap"]["reps"] = 49
        cfg["bootstrap"]["reps_robustness"] = 29
    paths = get_paths(cfg, synthetic=args.synthetic)
    log = get_logger("run_all", paths)
    log_environment(log)
    log.info("stages=%s synthetic=%s fast=%s", stages, args.synthetic, args.fast)
    t0 = time.time()

    if "tests" in stages:
        r = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT)
        if r.returncode != 0:
            log.error("unit tests failed: no results produced")
            sys.exit(1)
    if "data" in stages:
        if args.synthetic:
            from src.data.synthetic import generate
            generate(cfg, paths)
        elif not args.offline:
            from src.data import download_fred, download_official
            download_fred.download_all(cfg, paths)
            download_official.download_all(cfg, paths)
    if "build" in stages:
        from src.data.build_dataset import build
        build(cfg, paths)

    df = None
    if any(s in stages for s in ("analysis", "robustness", "review", "centring", "extensions", "figures", "tables")):
        from src.analysis.common import load_frame
        df = load_frame(cfg, paths)
        df.to_csv(paths.processed / "model_frame_daily.csv", date_format="%Y-%m-%d")

    if "analysis" in stages:
        from src.analysis import episodes, reserve_interaction, rolling_connectedness, tail_amplification
        episodes.describe(cfg, paths, df)
        tail_amplification.run(cfg, paths, df)
        reserve_interaction.run(cfg, paths, df.copy())
        rolling_connectedness.run(cfg, paths, df)
        episodes.episode_table(cfg, paths, df)
    if "robustness" in stages:
        from src.analysis import robustness
        from src.analysis.common import load_json
        robustness.run(cfg, paths, df)
        robustness.rolling_robustness(cfg, paths, df, load_json(paths.tables / "rq4_summary.json")["p"])
    if "review" in stages:
        from src.analysis import review_checks
        review_checks.run(cfg, paths, df)
    if "centring" in stages:
        from src.analysis import centring
        centring.run(cfg, paths, df)
    if "extensions" in stages and not args.synthetic:
        from src.analysis import extensions
        extensions.run(cfg, paths, df)
    if "figures" in stages:
        from src.viz.plots import all_figures
        all_figures(cfg, paths, df)
    if "tables" in stages:
        from src.paper_numbers import key_numbers
        from src.viz.tables import all_tables, write_macros
        all_tables(cfg, paths)
        write_macros(paths, key_numbers(cfg, paths))
    if "paper" in stages and not args.synthetic:
        paper = ROOT / "paper"
        job = "Varshney_Sharma_2026_Reserves_Tail_Spillovers_India"
        tex = ["pdflatex", "-interaction=nonstopmode", f"-jobname={job}", "main.tex"]
        for cmd in (tex, ["bibtex", job], tex, tex):
            subprocess.run(cmd, cwd=paper, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        log.info("paper built: %s", (paper / f"{job}.pdf").exists())
    from src.models.quantreg import FIT_STATS
    if FIT_STATS["fits"]:
        log.info("quantile fits: %d, of which %d reached the iteration limit", FIT_STATS["fits"],
                 FIT_STATS["iteration_limit"])
    log.info("done in %.1f min", (time.time() - t0) / 60)


if __name__ == "__main__":
    main()
