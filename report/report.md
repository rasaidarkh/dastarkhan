# Constrained Group Partitioning for Event Seating

Exact and metaheuristic methods with self-service input. Case studies: Kazakh toi and conference networking

Rassul Aidarkhanov, Anuza Akturina, Alisher Dautov, Dias Yerlan

## 1. Introduction

A large celebration in Kazakhstan, a toi, seats several hundred guests at round tables of about ten. The organizer assigns them by hand, usually in a spreadsheet. The typical mistakes are known to every family: relatives are split, or two people in conflict share a table. A toi is also expensive. A 2026 review based on OLX Kazakhstan data puts even a modest wedding at 4 to 5 million tenge without menu and rings [1].

The number of plans explains why this is hard by hand. Three hundred guests can be split into thirty tables of ten in about 10 to the power of 385 ways. Conferences face the same task with the opposite wish: colleagues should not sit together, and strangers with common topics should.

This project makes four contributions:

- One optimization model with two modes: event (toi) and conference.
- A comparison of an exact solver, two metaheuristics and three baselines on synthetic data with 30 to 1,000 people.
- A study of self-service input: which questions in an invitation form matter, and what happens when guests do not answer.
- A working prototype with an answer form, an organizer page and re-planning after cancellations.

## 2. Problem and objective

Input is a list of people, a list of tables with capacities, and a list of rules. The output assigns each person to one table. People who must sit together are merged into a unit u of size s(u). Table t has capacity c(t). The binary variable x(u,t) says that unit u sits at table t. The binary variable z(u,v,t) says that u and v both sit at table t. Each pair has a value w(u,v), which may be negative. A unit can also have a bonus b(u,t) for a table.

**Table 1.** Complete model. The objective is max Σ w(u,v)·z(u,v,t) + Σ b(u,t)·x(u,t).

| Constraint | Formula | Purpose |
|---|---|---|
| One table | Σₜ x(u,t) = 1 | every unit sits exactly once |
| Capacity | Σᵤ s(u)·x(u,t) ≤ c(t) | no table is overfilled |
| Conflict | x(u,t) + x(v,t) ≤ 1 | people in conflict are apart |
| Fixed seat | x(u,t*) = 1 | couple, panel speakers |
| Link, w > 0 | z(u,v,t) ≤ x(u,t) and z(u,v,t) ≤ x(v,t) | value only if both are there |
| Link, w < 0 | z(u,v,t) ≥ x(u,t) + x(v,t) − 1 | a penalty cannot be avoided |
| Capacity cut | Σᵥ s(v)·z(u,v,t) ≤ (c(t) − s(u))·x(u,t) | redundant, tightens the bound |

**Event mode.** A pair earns 3 points for the same kin group, 1 for the same age group, 1 for a common language, and 4 for each personal wish. A guest of 56 or older earns up to 2 points near the head table. **Conference mode.** A pair earns up to 4 points for common topics (Jaccard similarity of the topic sets), and 1 point each for the same track, a hiring match and a partner match. Two people from one organization lose 3 points. These values are our own choice. Section 8 tests how much they matter.

Graph partitioning, splitting a weighted graph into parts of limited size, is a special case of this model and is NP-hard [2]. We therefore do not expect an exact method to work at every size.

## 3. Related work

Bellows and Peterson modelled their own wedding as an integer program [3]. With 107 guests and 11 tables, a commercial solver ran for 36 hours. It returned a good plan, but no proof of optimality was reported. Lewis and Carroll studied seating plans for a commercial website [4]. They link the task to graph colouring and compare a heuristic with an integer program. Johnson et al. tested simulated annealing on graph partitioning, the core of our task [5]. Tabu search goes back to Glover [6]. Forming teams of experts is a related problem with a different goal: the team must cover required skills at low communication cost [7].

We add three things to this line of work: one model for two opposite social goals, an upper bound at every size, and a study of incomplete answers.

## 4. Data and self-service input

**All data is synthetic.** No real guest list was available. A generator creates an event from a size and a seed. Its assumptions were not measured at a real event; they are listed in `docs/DATA.md`. A toi has 10 seats per table and 10% spare seats. Households have 1 to 5 people. Guests belong to seven kin groups, for example the mother's relatives (nagashy) and the in-laws (kudalar). About 35% of guests name one to three wishes. There are 3 conflicts per 100 guests. A conference has 8 seats per table, one organization per 6 people, and one to five topics per person out of 20.

**Self-service input.** Each guest opens a personal signed link and fills in a short form: attendance, companions, language, kin group, age group and wishes. The form asks for consent and never for the names of companions. Answers are deleted 30 days after the event. A wish not to sit with somebody is a note for the organizer. It becomes a hard rule only when the organizer confirms it. The answers are exported as a table that the solver reads directly. The conference mode reads registration profiles instead.

## 5. Methods

### 5.1 Exact solver

We use CP-SAT from Google OR-Tools [8]. It accepts integers only, so weights are stored in thousandths of a point. Four techniques were tested to make the model faster:

- **Starting hint.** The solver starts from the greedy plan.
- **Symmetry breaking.** Identical tables can be renamed without changing the value. A unit may open a table only if an earlier unit uses the previous identical table. The head table is not identical to the others and is left out. Including it would cut off optimal plans.
- **Capacity cuts.** The neighbours of a unit must fit into the seats that remain at its table. Whole plans satisfy this anyway. Without the cut, the relaxation spreads each unit over all tables and collects almost every pair value.
- **Sparsification.** Only the k strongest pairs per person stay in the model. The final plan is always scored with all pairs. A bound of the reduced model is not a bound for the full problem, so we do not report it as one.

### 5.2 Heuristics and baselines

**Greedy** seats units in the order of their total weight, each at the table with the highest gain. **Simulated annealing** starts from the greedy plan. It proposes a random move of one unit or a swap of two, and accepts a loss d with probability exp(−d/T). The start temperature accepts 80% of sampled losses, and T then falls geometrically. A table of gains makes scoring a proposal O(1) and applying it O(U) for U units. **Tabu search** scores all moves and swaps in each step, O(U² + U·T) for T tables, and takes the best one. A unit may not return to its old table for 25 steps, unless this gives a new best plan.

There are two further baselines. **Random** picks a random table with free seats. The **manual rule** copies a careful organizer. At a toi, elders get the first tables and then each kin group fills the next seats. At a conference, colleagues are dealt to different tables.

### 5.3 Bound at any size and re-planning

A unit can collect at most the value of its best partners for the free seats at the largest table. The sum over all units, halved, is an upper bound that takes milliseconds even for 1,000 people. We report the better of this bound and the one from CP-SAT.

After cancellations, guests keep their tables. Late guests go to the best free seats. Then a local search applies improving moves while at most a given number of guests change tables.

## 6. Experimental setup

The main benchmark covers toi events with 30, 60, 100, 200, 500 and 1,000 guests and conferences with 40, 100, 200 and 400 people. Each size has five seeds and three sets of weights, which gives 15 runs per method and size and 900 runs in total. CP-SAT has 60 seconds and 8 threads per run. It uses all pairs up to 200 people and the 20 strongest pairs per person above that. The heuristics use one thread and stop after a fixed number of steps, so a seed reproduces the plan. Parameters of all methods were tuned on seeds 101 to 103, which no reported result uses.

Quality is the value of a plan divided by the best value any method found for the same input. Satisfaction is the value a person receives divided by the value of the best possible neighbours. An independent checker, which shares no code with the solvers, scores every plan and counts broken rules. We compare methods with paired Wilcoxon tests and the Holm correction. The 15 pairs per test share five sets of people, so they are not fully independent. The computer has an Intel Core Ultra 9 275HX with 24 cores and 64 GB of memory. We used Python 3.12 and OR-Tools 9.15.

## 7. Results

### 7.1 Quality and runtime

All 898 plans of the benchmark passed the independent checker without a broken rule. Table 2 and Figure 1 show the quality, Figure 2 the runtime. CP-SAT returned no plan in 2 of its 15 runs with 1,000 guests; its mean there covers the other runs. Random seating can be negative at a conference, because colleagues at one table cost points.

**Table 2.** Quality in percent of the best known plan, mean ± standard deviation over 15 runs.

| Mode, people | CP-SAT | Annealing | Tabu | Manual rule | Greedy | Random | SA time, s |
|---|---|---|---|---|---|---|---|
| Toi 30 | 100.0 ± 0.0 | 99.9 ± 0.1 | 99.8 ± 0.4 | 80.4 ± 14.5 | 67.1 ± 10.5 | 51.5 ± 4.9 | 0.3 |
| Toi 60 | 100.0 ± 0.0 | 99.2 ± 0.7 | 99.5 ± 0.6 | 73.3 ± 9.3 | 57.1 ± 4.8 | 48.0 ± 5.1 | 0.5 |
| Toi 100 | 99.4 ± 0.6 | 99.5 ± 0.6 | 99.6 ± 0.7 | 79.7 ± 5.6 | 59.4 ± 4.7 | 50.7 ± 4.5 | 0.7 |
| Toi 200 | 84.5 ± 7.1 | 100.0 ± 0.0 | 96.5 ± 2.6 | 84.0 ± 3.0 | 56.3 ± 4.3 | 45.5 ± 3.0 | 1.8 |
| Toi 500 | 89.8 ± 3.3 | 100.0 ± 0.2 | 95.4 ± 2.0 | 90.2 ± 2.4 | 56.8 ± 2.6 | 44.0 ± 2.5 | 4.7 |
| Toi 1000 | 57.7 ± 5.4 | 100.0 ± 0.0 | 97.5 ± 1.2 | 91.6 ± 3.3 | 61.0 ± 2.7 | 43.6 ± 2.3 | 11.2 |
| Conf. 40 | 96.5 ± 3.8 | 99.8 ± 0.6 | 99.5 ± 1.5 | 22.7 ± 22.0 | 48.9 ± 14.6 | -8.2 ± 52.3 | 0.7 |
| Conf. 100 | 84.7 ± 2.9 | 99.7 ± 0.8 | 99.5 ± 0.8 | 24.7 ± 3.2 | 42.6 ± 7.5 | 14.8 ± 9.3 | 2.7 |
| Conf. 200 | 50.8 ± 4.6 | 99.7 ± 0.4 | 99.4 ± 0.7 | 20.6 ± 1.5 | 37.1 ± 5.1 | 16.3 ± 5.2 | 5.7 |
| Conf. 400 | 48.1 ± 3.9 | 100.0 ± 0.1 | 99.1 ± 0.8 | 19.2 ± 1.6 | 38.8 ± 3.7 | 17.2 ± 3.1 | 13.2 |

Annealing is the most reliable method. Its mean quality never falls below 99.2% of the best known plan. CP-SAT is the best method up to 60 guests and equal to annealing at 100. Then it falls behind. Its rise at 500 guests has a technical reason: above 200 people it uses the reduced model. With 1,000 guests it never improves on its greedy starting plan. The mean distance of annealing to the proven upper bound is 8% at 1,000 guests and 20% at 400 conference participants. At conferences with 40 people it is 50%: the bound is loose there and proves little.

![Line charts of quality against the number of people for six methods](../figures/quality.png)

**Figure 1.** Quality by number of people.

![Line charts of runtime on a log scale for six methods](../figures/runtime.png)

**Figure 2.** Mean runtime by number of people.

### 7.2 Where the exact solver stops

In a separate study with three instances per size, CP-SAT proved every optimum up to 40 toi guests but only up to 24 conference participants. Figure 3 shows what each technique adds. With 100 guests, the plain model leaves a gap of 429%. The capacity cuts alone reduce it to 8%. With 200 guests the gaps are 9,985% and 18%.

![Dot plot of the gap for six model variants at 100 and 200 guests](../figures/cpsat_options.png)

**Figure 3.** Effect of each technique on the gap of CP-SAT.

### 7.3 Value of the form and missing answers

Figure 4 uses tois with 200 guests and annealing. We planned with only part of the form and scored the plan with the complete data. Households alone give 46% of the full quality, the level of random seating. The kin group adds most of the value and reaches 91%. Age adds about 6 points, language and wishes about one point each.

![Bar chart of form fields and line chart of response rates](../figures/self_service.png)

**Figure 4.** Quality with part of the form (left) and with missing answers (right).

If 30% of guests do not answer, quality falls to 87%. If the organizer fills in the kin group of the silent guests, it stays at 97%.

### 7.4 Conference: before and after

**Table 3.** Usual rule and optimized plan at a conference, mean of 15 runs.

| 200 people, 28 tables | Manual rule | Annealing |
|---|---|---|
| Mean satisfaction | 17% | 80% |
| Satisfaction of the least satisfied person | 0% | 8% |
| Pairs of colleagues at one table | 2.0 | 9.7 |

Table 3 shows a trade-off. The manual rule separates colleagues almost perfectly, but tablemates have little in common. The optimized plan raises mean satisfaction strongly and accepts 10 pairs of colleagues out of 846 possible ones.

### 7.5 Re-planning on the day

**Table 4.** 200 guests, about 10% cancel and 5% arrive late, mean of 5 events.

| Guests who may move | 0% | 5% | 10% | 20% | new plan |
|---|---|---|---|---|---|
| Guests moved | 0 | 10 | 19 | 29 | 65 |
| Quality, % of new plan | 93.3 | 97.0 | 98.4 | 99.0 | 100.0 |

Moving 10 guests recovers 97% of the quality of a completely new plan (Table 4). A new plan would move 65 guests.

## 8. Analysis

**Quality against runtime.** With 200 guests, annealing needs 1.8 seconds and CP-SAT uses its full minute, yet annealing finds the better plan in every run. Tabu search is several times faster on small inputs. At conferences with up to 200 people, its quality does not differ significantly from annealing. For tois of 200 guests and more it is 2 to 5% worse.

**The manual rule is a strong baseline for tois.** Annealing improves it by 25% at 30, 19% at 200 and 9% at 1,000 guests. Greedy is worse than the manual rule at every toi size, which we did not expect. But 93% of all pairs have some value, because they share at least a language or an age group. Greedy therefore fills an open table with slightly suitable guests instead of opening a table for the next family. Its tables mix 2.8 kin groups on average, against 1.7 for the manual rule and 1.3 for annealing. At conferences the order is reversed, because the manual rule looks only at organizations.

**Sparsification** helps one method and hurts the other. With the 20 strongest pairs per person, annealing keeps 97.5% of its quality at 200 guests and 96.5% at 1,000. It gains no speed, because its gain table has the same size. CP-SAT changes from 3,427 points with all pairs to 3,790 with 20 pairs per person, on three events. So the reduced model would also have been the better choice at 200 guests. It still stays 3% behind annealing there. We kept all pairs in the benchmark, because only the complete model gives a valid bound.

**Sensitivity to our weights.** We changed each weight by half and planned again. For tois, 61 to 69 of 200 guests change their table. But 67 also change it when only the random seed changes, so many different plans are almost equally good. Measured with the original weights, the mean loss stays below 0.7%. Only one weight matters clearly: halving the topic weight at a conference moves 82 people, against a noise level of 42, and costs 4.3%.

**Fairness.** The total value can hide a lonely guest. We also maximized the satisfaction of the least satisfied guest. With 30 guests this minimum rises from 46% to 61%, and the total value falls by 10%. An organizer can choose between the two goals, but only at sizes that CP-SAT can handle.

**More time for CP-SAT.** Four minutes instead of one reduce the mean gap at 100 people from 6.0% to 5.7% for tois and from 29% to 21% for conferences. No run reached a proof.

## 9. Limitations

- **Synthetic data.** Real kin groups overlap and real conflicts cluster around a few people. All percentages above describe our generator, not real events.
- **Weights and kinship rules are our own choice.** No tamada, elder or family has reviewed them. A high score is not proof that guests are happy.
- **No balance between tables.** With 200 guests, annealing leaves 2 of 22 tables empty on average and fills the others, like the manual rule. An organizer may prefer to spread the free seats.
- **Quality is relative.** Above the sizes that CP-SAT can prove, the best known plan may not be optimal. The upper bound limits the possible error but does not remove it.
- **CP-SAT depends on settings and machine.** We ran the exact series twice. In the first one, with symmetry breaking, no run with 1,000 guests returned a plan. We then tuned the settings on separate seeds and report the second series.
- **Prototype.** The form runs on one computer without HTTPS. Whoever has a guest's link can answer for the guest.

## 10. Conclusion and future work

One model covers two opposite goals, keeping families together and mixing colleagues. For small events CP-SAT proves the best plan. For larger ones simulated annealing gives the best plans in seconds, 19% above a careful manual rule at 200 guests. For self-service input, one answer matters most: the kin group. An organizer who knows it can plan well even when many guests stay silent.

The next steps are a pilot with real invitations, a review of the weights by a tamada and by families, and a balance term in the objective. Adding a fairness term to annealing would make the fair goal available for large events.

## References

[1] M. Maulenkulov, “Сезон свадеб в разгаре: сколько стоит торжество в Казахстане в 2026 году” (Wedding season at its peak: what a celebration costs in Kazakhstan in 2026), NUR.KZ, 7 August 2026. https://www.nur.kz/nurfin/rating/2409764-cezon-svadeb-v-razgare-skolko-stoit-torzhestvo-v-kazahstane-v-2026-godu/

[2] M. R. Garey, D. S. Johnson, L. Stockmeyer, “Some simplified NP-complete graph problems”, Theoretical Computer Science 1(3), 237–267, 1976. doi:10.1016/0304-3975(76)90059-1

[3] M. L. Bellows, J. D. L. Peterson, “Finding an optimal seating chart”, Annals of Improbable Research, 2012. Reprint: https://neatorama.com/2012/09/18/Finding-an-Optimal-Seating-Chart

[4] R. Lewis, F. Carroll, “Creating seating plans: a practical application”, Journal of the Operational Research Society 67(11), 1353–1362, 2016. doi:10.1057/jors.2016.34

[5] D. S. Johnson, C. R. Aragon, L. A. McGeoch, C. Schevon, “Optimization by simulated annealing: an experimental evaluation; Part I, graph partitioning”, Operations Research 37(6), 865–892, 1989. doi:10.1287/opre.37.6.865

[6] F. Glover, “Tabu search, Part I”, ORSA Journal on Computing 1(3), 190–206, 1989. doi:10.1287/ijoc.1.3.190

[7] T. Lappas, K. Liu, E. Terzi, “Finding a team of experts in social networks”, Proc. KDD 2009, 467–476. doi:10.1145/1557019.1557074

[8] Google, “CP-SAT Solver”, OR-Tools documentation. https://developers.google.com/optimization/cp/cp_solver

## Appendix: contribution statement

To be completed by the team before submission. The code, experiments, report draft and slides were prepared with the AI assistant Claude Code from a specification provided by the team.

**Table 5.** Contributions of the team members.

| Member | Student ID | Report sections | Modules and experiments | Slides |
|---|---|---|---|---|
| Rassul Aidarkhanov | 26MD0216 |  |  |  |
| Anuza Akturina | 26MD0217 |  |  |  |
| Alisher Dautov | 26MD0233 |  |  |  |
| Dias Yerlan | 26MD0236 |  |  |  |
