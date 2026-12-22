# Dastarkhan: progress report for the Endterm

Seating guests at large events with exact and heuristic optimization

Rassul Aidarkhanov (26MD0216), Anuza Akturina (26MD0217), Alisher Dautov (26MD0233), Dias Yerlan (26MD0236)

## 1. The problem and why it matters

Organizers of tois, conferences and team events split hundreds of people into tables by hand, usually in a spreadsheet. Typical failures: a family is split, two people in conflict share a table, or all colleagues of one company sit together at a networking dinner. Our task: given people, tables with capacities and preferences between pairs of people, give every person one table so that no hard rule is broken and the total value of the people who share a table is as large as possible. Trying every plan is impossible: 300 guests can be split into 30 tables of ten in about 10³⁸⁵ ways.

## 2. Generated test cases

We have no real guest list yet, so every test event comes from a generator (`data/generator.py`). It creates a toi or a conference from a size and a seed, so each test can be repeated. A toi has 10 seats per table, 10% spare seats, households of 1 to 5 people and seven family sides. About 35% of the guests name one to three wishes, and there are 3 conflicts per 100 guests. None of these shares was measured at a real event; all of them are listed in `docs/DATA.md`. The first benchmark uses tois with 30, 60 and 100 guests and a conference with 40 people, 3 seeds each.

## 3. Model and algorithms

**Model.** People who must sit together are merged into one unit. The variable x(u,t) is 1 if unit u sits at table t, and z(u,v,t) is 1 if units u and v share table t. A pair at one table brings points: 3 for the same family side, 1 for the same age group, 1 for a common language and 4 for a personal wish. We maximize the points of all pairs that share a table, plus a small bonus for elders near the head table. Hard rules: every unit has exactly one table, no table is overfilled, people in conflict never share a table, and fixed seats are kept. The weights are our own choice.

**Why this approach.** The task contains graph partitioning with capacities, which is NP-hard, so no exact method stays fast as the event grows. We therefore combine two kinds of methods. The exact solver CP-SAT from Google OR-Tools returns a plan and an upper bound; when they meet, the plan is proven to be the best. For larger events we use two fast methods that improve a plan step by step: simulated annealing, which sometimes accepts a worse plan to leave a dead end, and tabu search, which takes the best swap and forbids going back. A greedy method, a manual rule that imitates a careful organizer, and random seating are the baselines. The fast methods do not use CP-SAT. Its upper bound tells us how good their plans are.

## 4. Prototype and first results

The prototype has a command line (`python -m dastarkhan solve` and `compare`) and an organizer page that shows the tables, the score and the broken rules (Figure 1). A checker that shares no code with the solvers scores every plan again.

**Table 1.** Mean points of the plan for generated tois, 3 seeds. The exact solver stops after 15 seconds.

| Method | 30 guests | 60 guests | 100 guests | Seconds, 100 guests |
|---|---|---|---|---|
| Exact solver (CP-SAT) | 485 | 1,053 | 1,757 | 15.20 |
| Simulated annealing | 485 | 1,048 | 1,829 | 0.68 |
| Tabu search | 485 | 1,052 | 1,823 | 0.10 |
| Manual rule | 344 | 782 | 1,407 | 0.00 |
| Greedy | 299 | 609 | 1,129 | 0.00 |
| Random | 252 | 510 | 954 | 0.00 |

With 30 guests the exact solver proves the best plan in about 1 second. With 60 guests it is not finished after 15 seconds, and the gap to the upper bound is 6%. With 100 guests the gap is 12%, and annealing finds a better plan in under a second. No plan of any method breaks a rule. On 30 small events with 5 to 8 people the exact solver finds the same result as trying every plan.

A first run of the full benchmark with up to 1,000 guests has also finished. Checking and interpreting it is work for the Final.

![Seven tables with guests coloured by family side, objective 1093.3, no violations](../figures/demo_endterm.png)

**Figure 1.** Organizer page: a generated toi with 60 guests, seated by simulated annealing.

## 5. Responsibilities and work before the Final

**Table 2.** Responsibilities of each team member.

| Member | Student ID | Responsible for | Before the Final |
|---|---|---|---|
| Alisher Dautov | 26MD0233 | Problem, data and weights | Check the weights with a person who has organized a toi |
| Dias Yerlan | 26MD0236 | Model and exact solver (CP-SAT) | Balance between tables in the model, so that no table stays empty |
| Anuza Akturina | 26MD0217 | Fast methods and experiments | Analysis of the runs with up to 1,000 guests |
| Rassul Aidarkhanov | 26MD0216 | Prototype, tests and live demo | Guest form: names instead of guest codes |
| All four |  | Report | 6 to 8 pages, with the contribution of each member |

Three of these tasks answer weaknesses we already know. The weights were chosen by us and no organizer has checked them. The score does not reward equal tables, so a table can stay empty. In the guest form a guest must type the codes of other guests, which a real guest does not know.

**Tools.** The code, the tests, the slides and the draft of this report were prepared with the AI assistant Claude Code from our specification. Each member is responsible for one part and explains it.
