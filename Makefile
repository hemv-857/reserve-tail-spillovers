# Requires GNU make. On Windows without make, use: python run_all.py [stage ...]
PY ?= python

.PHONY: all test data features models analysis figures paper journal synthetic refs clean
all: test data features models figures paper
test:
	$(PY) -m pytest -q
data:
	$(PY) run_all.py data
features:
	$(PY) run_all.py build
models analysis:
	$(PY) run_all.py analysis robustness
figures:
	$(PY) run_all.py figures tables
refs:
	$(PY) -m src.verify_refs
paper:
	$(PY) run_all.py paper
synthetic:
	$(PY) run_all.py tests data build analysis robustness figures tables --synthetic --fast
clean:
	rm -rf results/cache/* results/tables/* results/figures/*
journal:
	$(PY) run_all.py centring extensions figures --offline
	$(PY) -m src.paper_numbers_journal
	cd paper_journal && pdflatex -interaction=nonstopmode -jobname=Varshney_Sharma_2026_Spurious_Tail_Spillovers main.tex && bibtex Varshney_Sharma_2026_Spurious_Tail_Spillovers && pdflatex -interaction=nonstopmode -jobname=Varshney_Sharma_2026_Spurious_Tail_Spillovers main.tex && pdflatex -interaction=nonstopmode -jobname=Varshney_Sharma_2026_Spurious_Tail_Spillovers main.tex
	cd paper_journal && pdflatex -interaction=nonstopmode -jobname=Varshney_Sharma_2026_Spurious_Tail_Spillovers_Supplement supplement.tex && bibtex Varshney_Sharma_2026_Spurious_Tail_Spillovers_Supplement && pdflatex -interaction=nonstopmode -jobname=Varshney_Sharma_2026_Spurious_Tail_Spillovers_Supplement supplement.tex && pdflatex -interaction=nonstopmode -jobname=Varshney_Sharma_2026_Spurious_Tail_Spillovers_Supplement supplement.tex
