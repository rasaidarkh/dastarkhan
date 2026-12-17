# Endterm demo, about 2 minutes, Rassul Aidarkhanov

The Endterm asks for the problem, generated test cases, the model, a prototype and the
responsibilities. This demo shows the prototype on one small generated toi. The demo for the Final
is in `docs/DEMO.md`. The talk before this demo is in `slides/endterm_notes.md`.

Before the talk: start the page in PowerShell, open http://localhost:8501, press Solve once.

```
.venv\Scripts\python -m streamlit run app/streamlit_app.py
```

| Time | Do | Say |
|---|---|---|
| 0:00 | Data "60 guests" is already chosen. Point at the line under the title | "This is a generated toi: 60 guests in 31 families, 7 tables, one conflict." |
| 0:15 | Method "Simulated annealing", press Solve | "Annealing answers in half a second." |
| 0:25 | Point at Violations: 0, then at one table | "Colours are kin groups. A separate checker found no broken rule." |
| 0:45 | Method "Exact (CP-SAT)", press Solve. It runs 10 seconds | While it runs: "The exact solver searches for the best plan and also proves an upper bound." |
| 1:00 | Point at Optimality gap | "No plan can be more than about 8% better than this one." |
| 1:10 | Tab Compare, press Compare all methods. It runs 11 seconds | While it runs: "Now all six methods solve the same event." |
| 1:25 | Point at the Objective column, then at Violations | "Random seating gives 467 points, the manual rule 800, annealing and tabu about 1,095. No method breaks a rule." |

## Numbers to expect

Leave the seed at 1 and the time limit at 10 seconds.

| Step | On the screen |
|---|---|
| Annealing | Objective 1093.3, Violations 0, Runtime about 0.5 s, Optimality gap "unknown" |
| Exact | Objective between 1085 and 1100, Violations 0, Runtime 10 s, Optimality gap about 8% |
| Compare | Random 467.0, Manual rule 799.7, Greedy 600.7, Annealing 1093.3, Tabu 1096.7, Exact between 1085 and 1100 |

The exact solver uses several threads, so its numbers change a little from run to run. All other
numbers are always the same.

## Questions this demo invites

- **Why is the gap "unknown" for annealing?** Annealing gives a plan but no upper bound. Only the
  exact solver proves a bound.
- **Why is greedy (601) worse than the manual rule (800)?** Almost all pairs share something, for
  example a language. Greedy fills open tables with slightly suitable guests and mixes families.
  The manual rule seats kin group after kin group.
- **Why is tabu better than annealing here?** This is one event. Over 15 events of this size both
  are within 1% of the best plan.
- **Is the data real?** No. A generator creates the event from a size and a seed.
- **Why is table T003 empty?** There are 70 seats for 60 guests, and the score does not reward
  equal tables. Balancing the tables is an open point.

## Not shown at the Endterm

Events with 200 and more guests, the conference mode, the guest form, re-planning after
cancellations and the experiments. They belong to the Final.

If the page fails: run the same comparison in the terminal. It also prints the upper bound.

```
.venv\Scripts\python -m dastarkhan compare --mode event --people data/main/event_60/people.csv --tables data/main/event_60/tables.csv --rules data/main/event_60/rules.csv --time-limit 10
```
