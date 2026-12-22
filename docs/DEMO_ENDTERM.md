# Endterm demo, about 1 minute, Rassul Aidarkhanov

The Endterm is a progress update: 5 minutes to present and 1 minute for questions. The demo is
the concrete example: two clicks on one small generated toi. It comes after slide 4; the talk is
in `slides/endterm_notes.md`. The demo for the Final is in `docs/DEMO.md`.

Before the talk: start the page in PowerShell, open http://localhost:8501, press Solve once and
then reload the page.

```
.venv\Scripts\python -m streamlit run app/streamlit_app.py
```

| Time | Do | Say |
|---|---|---|
| 0:00 | Nothing: "60 guests" and "Simulated annealing" are already chosen | "This is the organizer page with a generated toi: sixty guests and seven tables." |
| 0:10 | Press Solve, point at Violations: 0 and at one table | "Annealing seats them in half a second. Colours are family sides, and no rule is broken." |
| 0:25 | Tab Compare, press Compare all methods. It runs 11 seconds | While it runs: "Now six methods solve the same event." |
| 0:45 | Point at the Objective column | "Random seating gives 467 points, the manual rule 800, annealing and tabu about 1,095." |

## Numbers to expect

Leave the seed at 1 and the time limit at 10 seconds.

| Step | On the screen |
|---|---|
| Solve | Objective 1093.3, Violations 0, Runtime about 0.5 s, Optimality gap "unknown" |
| Compare | Random 467.0, Manual rule 799.7, Greedy 600.7, Annealing 1093.3, Tabu 1096.7, Exact between 1085 and 1100 |

The exact solver uses several threads, so its number changes a little from run to run. All other
numbers are always the same.

## Questions this demo invites

- **Why is the gap "unknown" for annealing?** Annealing gives a plan but no upper bound. Only the
  exact solver proves a bound. For this event it says: at most about 8% can be missing.
- **Why is greedy (601) worse than the manual rule (800)?** Almost all pairs share something, for
  example a language. Greedy fills open tables with slightly suitable guests and mixes families.
  The manual rule seats kin group after kin group.
- **Why is tabu better than annealing here?** This is one event. Over 15 events of this size both
  are within 1% of the best plan.
- **Is the data real?** No. A generator creates the event from a size and a seed.
- **Why is table T003 empty?** There are 70 seats for 60 guests, and the score does not reward
  equal tables. Balancing the tables is a task for the Final.

## If there is time, or if somebody asks about the exact solver

Choose the method "Exact (CP-SAT)" and press Solve. It runs 10 seconds and then shows an
Optimality gap of about 8%: no plan can be more than about 8% better than this one.

## If the page fails

Run the same comparison in the terminal. It also prints the upper bound.

```
.venv\Scripts\python -m dastarkhan compare --mode event --people data/main/event_60/people.csv --tables data/main/event_60/tables.csv --rules data/main/event_60/rules.csv --time-limit 10
```
