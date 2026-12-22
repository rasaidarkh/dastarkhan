PY := $(if $(wildcard .venv/Scripts/python.exe),.venv/Scripts/python.exe,.venv/bin/python)

.PHONY: test lint demo app api data quick repro full tables report slides endterm

test:
	$(PY) -m pytest --cov

lint:
	$(PY) -m ruff check .
	$(PY) -m ruff format --check .
	$(PY) -m mypy

demo:
	$(PY) -m dastarkhan compare --mode event --people data/main/event_60/people.csv --tables data/main/event_60/tables.csv --rules data/main/event_60/rules.csv --time-limit 10

app:
	$(PY) -m streamlit run app/streamlit_app.py

api:
	$(PY) -m api.server run

data:
	$(PY) -m data.generator

# Preliminary benchmark. Finished runs are kept; delete the CSV to start again.
quick:
	$(PY) -m experiments.run_bench prelim

# Repeats the deterministic part of the preliminary benchmark and compares every objective.
repro:
	$(PY) -m experiments.run_bench repro

# All experiments. Finished runs are kept; delete the CSV files in results/final to start again.
full:
	$(PY) -m experiments.run_bench full
	$(PY) -m experiments.studies
	$(MAKE) tables

tables:
	$(PY) -m experiments.stats
	$(PY) -m experiments.plots

report:
	$(PY) -m report.build

slides:
	$(PY) -m slides.build

# The five slides and the progress report for the Endterm; the files for the Final are not touched.
endterm:
	$(PY) -m slides.endterm
	$(PY) -m report.progress
