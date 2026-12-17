# Decisions and assumptions

## To confirm with the team

| Topic | Current state |
|---|---|
| Mode A weights | kin 3, age 1, language 1, wish 4 per direction, elder bonus 2. The specification gives no values, so these are our choice. They decide what a good seating is. |
| Data | synthetic. The dataset archive named in the specification does not exist, so `data/generator.py` was written for this project. Its assumptions are in DATA.md. |
| Kinship rules | not checked with a tamada or with family members. |
| Python | 3.12 instead of 3.11, because 3.12 is installed and tested. |

## Differences from the specification

| Decision | Reason |
|---|---|
| Pairs with a negative weight use z >= x + x - 1 | With only z <= x the solver sets z = 0 and the same-organization penalty is never paid. A test fails without this. |
| Symmetry breaking only among truly equal tables | Fixing the first household to table 1 can cut off the optimum, because table 1 is the head table. A test fails without this. |
| z is a 0/1 variable | CP-SAT has no continuous variables. The optimum is the same. |
| Households are contracted to one unit | Equivalent to x[i,t] = x[j,t], with fewer variables. |
| Annealing and tabu parameters tuned (tabu tenure 25 instead of 12) | Chosen on seeds 101-103, which no reported result uses. See results/final/tuning.csv. |
| Symmetry breaking is off by default | With the capacity cuts it makes CP-SAT slower. Chosen on the same tuning seeds by mean quality, see results/final/tuning_exact.csv. It is still implemented and measured in the study cpsat_options. |
| Exact solver limited to 60 s instead of 120 s | Keeps the full run at about an hour and a half. The time-limit study shows what more time changes. |
| Exact model with all pairs up to 200 people, 20 strongest pairs per person above | The complete model has tens of millions of variables at 1,000 people. |
| Significance tests pair seeds and scenarios | Five seeds alone cannot give p < 0.0625 in a Wilcoxon test. |
| Talk of 5 minutes, demo 2, questions 2 | The official course slot is 9 minutes, not the 10 of the specification. |
| Capacity cuts added | They are the only technique that makes the bound useful at 100 guests and more. They can be switched off in the config for the ablation. |
| No optimality gap for a sparsified model | A bound for the reduced problem is not a bound for the full one. The bound of the reduced model is stored separately. |
| Manual rule in conference mode deals organizations across tables | Filling tables organization by organization would be a straw man: a human organizer would not do it. |

## Modelling

- Weights are stored as integers in 1/1000 of a point, so all solvers optimize the same number.
- `other` is not a relationship: two people with kin_group `other` gain nothing from it.
- Unknown age never matches, not even another unknown age.
- A companion takes a seat, inherits kin group and language, and stays with the guest.
- Guests who answer `maybe` get a seat. Switch `include_maybe` off to change this.
- `avoid` becomes a conflict only when the organizer adds it to the rules. Until then it is a note.
- The couple sits at the table with the lowest prestige number.
- Ties in sparsification go to the nearer row in the file, so row order has a small influence.

## Solvers

- Simulated annealing and tabu search stop after a fixed number of steps, so a seed reproduces the
  result. If the time limit interrupts them, the result says so.
- CP-SAT with several workers and a time limit is not deterministic. Only proven optima reproduce.
- The random baseline is random but not exactly uniform over all seatings.
- Every result is scored again by `constraints.py`, which shares no code with the solvers.

## Privacy (RSVP prototype)

- Runs on this computer only. No third-party scripts, fonts or analytics.
- Links are signed with HMAC-SHA256 and expire 7 days after the event.
- The access log is off, because the address contains the token.
- The token in the address also protects the form against cross-site requests.
- 30 requests per minute and address; data is deleted 30 days after the event.
- Names of companions are not asked for at all. The model does not need them.

## Data

- Every reported result uses `data/generator.py`. `data/samples/` was written by hand and
  `tests/factories.py` creates noise; both serve tests only.
- No real or semi-real event data was available to check the generator.

## Two series of the exact solver

The first full run used all three techniques at once. The study cpsat_options then showed that this
is not the best setting, so the setting was tuned like the heuristics and all exact runs were
repeated. Only the second series is reported. No conclusion about the heuristics depends on this:
their runs were not repeated.

With 1,000 guests the first series returned no plan in any of 15 runs. The second returned 13 plans,
and none of them was better than the greedy plan it started from. An interrupted repetition of the
first series returned the greedy plan three times out of three, so the outcome at this size also
depends on the load of the computer. The safe conclusion is that 60 seconds are not enough here.

In the benchmark the exact solver uses all pairs up to 200 people, because only the complete model
gives a valid bound. The study sparsification_exact shows that 20 pairs per person give better plans
at 200 guests, but still worse ones than annealing.
