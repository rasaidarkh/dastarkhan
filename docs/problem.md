# Problem

## Why it matters

Organizers of tois, conferences and team events split hundreds of people into tables by hand.
Typical failures: a family is split, two people in conflict share a table, all colleagues from one
company sit together at a networking dinner.

## Task

Given people, tables with capacities and pairwise preferences, assign every person to one table so
that all hard rules hold and the total value of shared tables is as large as possible.

| | Event (toi) | Conference |
|---|---|---|
| Input | RSVP answers of the guests | registration profiles |
| Good neighbours | same kin group, age, language, personal wishes | shared topics and track, matching goals |
| Penalty | none | colleagues at one table |
| Seat preference | elders near the head table | none |

Hard rules in both modes: capacity, conflicts, people who must sit together, fixed seats.

## Model

People who must sit together are merged into a **unit** u of size s_u. Tables t have capacity c_t.

- x[u,t] = 1 if unit u sits at table t
- z[u,v,t] = 1 if u and v both sit at table t
- w[u,v] = net weight of the pair (may be negative), b[u,t] = seat bonus

Maximize sum w[u,v] * z[u,v,t] + sum b[u,t] * x[u,t], subject to:

1. Every unit has one table: sum over t of x[u,t] = 1
2. Capacity: sum over u of s_u * x[u,t] <= c_t
3. Conflict (u,v): x[u,t] + x[v,t] <= 1 for every t
4. Fixed seat: x[u,t*] = 1
5. Link for w > 0: z[u,v,t] <= x[u,t] and z[u,v,t] <= x[v,t]
6. Link for w < 0: z[u,v,t] >= x[u,t] + x[v,t] - 1
7. Capacity cut (redundant, tightens the bound): sum over v of s_v * z[u,v,t] <= (c_t - s_u) * x[u,t]

## Why it is hard

With two or more tables this contains graph partitioning with capacities, which is NP-hard. The
exact model has O(U*T) variables x and O(P*T) variables z for P weighted pairs, and its search is
exponential in the worst case.

| Method | Work per step |
|---|---|
| Greedy | O(U*(U+T)) for the whole construction |
| Simulated annealing | O(1) to evaluate a move, O(U) to apply it |
| Tabu search | O(U^2 + U*T) per iteration, the whole neighbourhood |
| CP-SAT | exponential in the worst case, but gives an upper bound |
