# Speaker notes for the Final

574 words, about 4:44 of the 5 minutes, then the live demo (2 minutes) and questions (2 minutes). Square brackets are actions, not words.

| Speaker | Slides | Responsible for |
|---|---|---|
| Alisher Dautov | 1, 2, 3 | Problem, data and weights |
| Dias Yerlan | 4, 5 | Model and exact solver (CP-SAT) |
| Anuza Akturina | 6, 7, 8 | Fast methods and experiments |
| Rassul Aidarkhanov | 9, 10, 11 and the live demo | Prototype, tests and live demo |

## 1. Dastarkhan

0:00 to 0:07, Alisher Dautov

Good afternoon. We are team Dastarkhan. We let a computer decide who sits with whom.

## 2. Seating 300 guests by hand leads to mistakes

0:07 to 0:32, Alisher Dautov

Imagine a toi with three hundred guests and one spreadsheet. [point at table 7] Two people who do not speak to each other got the same table, and nobody noticed. Even a modest wedding costs four to five million tenge, without the menu and the rings. It should not fail because of a seating plan.

## 3. Now the organizer chooses the rules

0:32 to 1:11, Alisher Dautov

At the Endterm you told us that fixed weights are too simple and that the organizer should decide. So we built a rule constructor. [point at the table] The organizer keeps the guest list with names and says what matters: which family sides sit together or apart, husband and wife, children, elders near the head table. Every rule either gives points or always holds. There are three ready sets to start from, for example in-laws mixed with the relatives of the hosts.

## 4. Good neighbours bring points to the plan

1:11 to 1:46, Dias Yerlan

Every rule becomes a number in one model. A rule with points gives a value to a pair of guests, and we maximize the total value of people who share a table. [point at the tables] A rule that always holds becomes a constraint: no table is overfilled, a household stays together, and people in conflict are apart. We cannot try every plan: for three hundred guests their number is a one with 385 zeros.

## 5. One extra rule helped the exact solver most

1:46 to 2:14, Dias Yerlan

The exact solver returns a plan and a ceiling that no plan can beat. The gap between them shows how much could still be missing. [point at the first bar] With the plain model it is 429 percent. We added one rule: the neighbours of a guest must fit into the seats left at the table. Now it is 8 percent.

## 6. Fast methods improve a plan step by step

2:14 to 2:42, Anuza Akturina

For large events we improve a plan step by step. Annealing tries a random swap and sometimes accepts a worse plan, so it can leave a dead end. Tabu takes the best of all swaps and forbids going back. [point at the numbers] A separate checker found no broken rule. On small events the exact solver agrees with trying every plan.

## 7. From 200 guests on, annealing is the best

2:42 to 3:13, Anuza Akturina

[left chart] One hundred percent is the best plan any method found. The exact solver wins up to sixty guests. From one hundred on, annealing is as good or better. At two hundred it beats a careful manual rule by 19 percent. [right chart] The exact solver uses its full minute. Annealing needs 11 seconds for a thousand guests, and at most 8 percent can be missing.

## 8. New rules change the plan, annealing stays the best

3:13 to 3:53, Anuza Akturina

[left chart] We seated the same two hundred guests under three sets of rules. Annealing is the best method every time. The manual rule seats family by family, so it loses when the rules ask for mixing: it falls from 86 percent to 59. [right table] And the plans follow the rules. With the classic set, 10 in-laws share a table. With the mixed set it is 5. With the third set every child sits at a kids' table. No plan breaks a rule.

## 9. The program works, but we need real data

3:53 to 4:21, Rassul Aidarkhanov

What can we not promise yet? All our data is generated. The ready sets of rules are our own choice, and no tamada has checked them. A rule with few points can lose against the others, so the page shows how every rule was kept. Next, we want a real guest list and advice from a tamada.

## 10. Now live: one guest list, three sets of rules

4:21 to 4:28, Rassul Aidarkhanov

Now live: one guest list with sixty guests, and three sets of rules.

## Live demo

2 minutes, Rassul Aidarkhanov. The script with the numbers to expect is in docs/DEMO.md.

## 11. Thank you! Questions?

4:28 to 4:44, Rassul Aidarkhanov

Each of us is responsible for one part and answers questions about it. The code was written with the AI assistant Claude Code under our direction. Thank you. We are happy to answer.

## After the talk

Questions: 2 minutes. The slides after the last one are backup for questions.

## Likely questions

**What changed after the Endterm?** The weights became data. The organizer keeps the guest list with names and builds the rules: family sides together or apart, husband and wife, children, elders and honoured guests, named guests. Each rule gives points or always holds. We also ran the six methods under three sets of rules.

**Where do the weights come from?** The ready sets are our own choice, and the organizer can change every number. If a toi weight changes by half, the new plan loses on average at most 0.7%, measured with the original weights. So small changes matter little; the kind of rule matters more.

**How should an organizer choose the points?** By looking at the result, not at the numbers. The page shows how every rule was kept. Example: with 2 points for elders, 34% of them sit at the front tables. With 8 points it is 70%, and the plan keeps 100% of its value by the classic rules.

**What if two rules contradict each other?** Rules with points are traded off by the score. Rules that always hold can make an event impossible. Then the program names the rule, for example that the children do not fit at the kids' tables.

**Did the solvers need new code for the rules?** Almost none. Every rule becomes a pair value, a seat bonus, a merged group, a conflict or a banned table. Only the banned table is new, for the kids' table.

**Why is the exact solver worse with the new rules?** Penalties weaken its ceiling. With 60 guests the gap after one minute is 7% with the classic set and 13% with the set where everybody meets new people.

**Why does the exact solver get better again at 500 guests?** Above 200 people it uses only the 20 strongest pairs per person. The smaller model is easier to search. It would also help at 200 guests (slide A3), but the plans stay 3% behind annealing.

**Why not give the exact solver more time?** We tried four minutes instead of one. With 100 guests the gap falls only from 6.0% to 5.7%.

**How do you know that the programs are correct?** On small events the exact solver equals trying every plan, also with random rules of every kind. A checker that shares no code with the solvers scores every plan again.

**Why is greedy worse than the manual rule?** Greedy reaches 56% and the manual rule 84% at 200 guests. Almost all pairs share something, for example a language. So greedy fills open tables with slightly suitable guests and mixes families. The manual rule seats family by family.

**Do guests still fill in a form?** They can: the form with a personal link still works. For the Final the organizer enters the list, as the review suggested.

**Is the data real?** No. Everything is generated; the assumptions are on slide A6.

**Who did what?** Answer in your own words and truthfully. The last slide says what each of us is responsible for. The code was written with Claude Code; the report says so.
