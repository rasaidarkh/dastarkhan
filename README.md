# Dastarkhan

Seats people at tables so that the right people sit together and no hard rule is broken.
One optimization model, two kinds of input: a toi (guests answer an RSVP form) and a conference
(known registration profiles).

## Install

Python 3.12.

```
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt      # Linux, macOS: .venv/bin/python
.venv/Scripts/python -m pip install --no-deps -e .
```

## Run

| Command | What it does |
|---|---|
| `make demo` | compares all six methods on a toi with 60 guests; the exact solver gets only 10 seconds, so a fast method can beat it |
| `make app` | starts the organizer page at http://localhost:8501; without make: `.venv/Scripts/python -m streamlit run app/streamlit_app.py`. For a toi the organizer edits the guest list and builds the rules there |
| `make test`, `make lint` | tests with coverage; ruff and mypy --strict |
| `make repro` | repeats part of the benchmark and compares it with the stored numbers (under a minute) |
| `make full` | all experiments, tables and figures, about 2 hours; finished runs in `results/final` are kept, so delete the CSV files to start again |
| `python -m experiments.tuning` | repeats the choice of the solver parameters |
| `make report`, `make slides` | rebuilds the report and the deck from the CSV files (the PDF of the deck needs PowerPoint on Windows) |
| `make endterm` | builds the five slides for the Endterm, `slides/dastarkhan_endterm.pptx`, with notes, and the progress report `report/progress_report.docx` |

Your own files:

```
python -m dastarkhan solve --mode event --people guests.csv --tables tables.csv --rules rules.csv --method sa --out seating.csv
python -m dastarkhan solve --mode event ... --preferences my_rules.yaml     # the organizer's own rules, see docs/RULES.md
```

RSVP form on this computer (PowerShell):

```
$env:DASTARKHAN_SECRET = "any long random text"
$env:DASTARKHAN_ADMIN_TOKEN = "another random text"
python -m api.server invite toi 2027-06-01 G1 G2 G3     # prints one personal link per guest
python -m api.server run
curl.exe -H "X-Admin-Token: another random text" http://127.0.0.1:8000/admin/export/toi -o guests.csv
```

## Where things are

| File | Content |
|---|---|
| `config/default.yaml` | every weight and solver parameter |
| `dastarkhan/schemas.py` | columns of the input files |
| `dastarkhan/model/weights.py` | how much two people gain from sharing a table |
| `dastarkhan/preferences.py`, `docs/RULES.md` | the rule constructor for a toi: the organizer's own rules as data, and what each rule means |
| `dastarkhan/model/constraints.py` | independent check of the objective and the hard rules |
| `dastarkhan/model/units.py` | households contracted to single units |
| `dastarkhan/solvers/` | random, manual rule, greedy, simulated annealing, tabu search, CP-SAT |
| `docs/problem.md` | problem, model, complexity |
| `docs/DECISIONS.md` | every assumption and why it was made |
| `data/generator.py` | synthetic events; assumptions in `docs/DATA.md` |
| `experiments/` | benchmark, studies (also of the rule sets: `python -m experiments.studies rule_sets rule_strength`), statistics, figures |
| `config/team.yaml` | names, IDs and contributions for the report and the slides |
| `results/` | every number used in the report and the slides |
| `report/`, `slides/` | the report, the deck with speaker notes, and the code that builds them; picture sources are in `slides/images/SOURCES.md` |
| `docs/DEMO.md`, `docs/DEMO_ENDTERM.md` | scripts for the live demo at the Final and at the Endterm |

## Reproducibility

Random, manual rule, greedy, annealing and tabu search give the same objective for the same seed.
The exact solver runs on 8 threads under a time limit, so only its proven optima repeat exactly.
Data is synthetic; no real person appears in this repository. The names in `data/main/toi_invited_60` are invented.
