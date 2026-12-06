PYTHON ?= .venv/bin/python

.PHONY: run test bench
run:
	PYTHONPATH=src $(PYTHON) -m portfolio_sim.cli --seed 17 --days 504 --clients 50

test:
	PYTHONPATH=src $(PYTHON) -m pytest -q

bench:
	PYTHONPATH=src $(PYTHON) bench/run_seeds.py
