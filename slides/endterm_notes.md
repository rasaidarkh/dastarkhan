# Speaker notes for the Endterm

597 words, about 4.9 minutes at the pace of the talk for the Final. Square brackets are actions, not words.

| Speaker | Slides | Responsible for |
|---|---|---|
| Alisher Dautov | 1 to 4 | Problem, data and weights |
| Dias Yerlan | 5 to 7 | Model and exact solver (CP-SAT) |
| Anuza Akturina | 8 and 9 | Fast methods and experiments |
| Rassul Aidarkhanov | 10, 11 and the demo | Prototype, tests and live demo |

## 1. Dastarkhan

0:00 to 0:07, Alisher Dautov

Good afternoon. We are team Dastarkhan. We let a computer decide who sits with whom.

## 2. Seating 300 guests by hand leads to mistakes

0:07 to 0:40, Alisher Dautov

Imagine a toi with three hundred guests and one spreadsheet. [point at table 7] Two people who do not speak to each other got the same table, and nobody noticed. At conferences it is the opposite: colleagues who meet every day end up side by side. Even a modest wedding costs four to five million tenge, without the menu and the rings. It should not fail because of a seating plan.

## 3. We cannot try every possible plan

0:40 to 1:10, Alisher Dautov

Why not simply try every plan? The number of plans is a one with 385 zeros. In two thousand twelve, two researchers gave a wedding with one hundred and seven guests to professional software. After thirty-six hours it had a good plan, but they reported no proof that it was the best. So we compare exact search with fast methods.

## 4. We test on generated events

1:10 to 1:42, Alisher Dautov

We have no real guest list yet. So all test events come from a generator. It creates a toi or a conference of any size from one number, the seed, so every test can be repeated. [point at the table] A toi has ten seats per table and households of one to five people. None of these shares was measured at a real event.

## 5. Good neighbours bring points to the plan

1:42 to 2:08, Dias Yerlan

Every pair of people has a value: same family, same language, a personal wish. We maximize the total value of people who share a table. [point at the tables] Three rules are never broken: no table is overfilled, a household stays together, and people in conflict are apart. This is graph partitioning, a problem known to be hard.

## 6. The model uses only 0/1 variables

2:08 to 2:42, Dias Yerlan

Here is the same model in formulas. x says that a household sits at a table. z says that two households share it. [point at the first row] We maximize the points of all pairs that share a table. Every household gets one table, no table is overfilled, and a conflict never shares a table. The last row is our addition. It does not change the answer, but it helps the solver.

## 7. CP-SAT solves this model exactly

2:42 to 3:23, Dias Yerlan

We give this model to CP-SAT, an open solver from Google. It returns a plan, and a ceiling that no plan can beat. When they meet, the plan is proven to be the best. [point at the table] For thirty guests this takes about 1 second. For sixty guests it is not done after 15 seconds, and up to 6 percent can be missing. So we use it for small events, and as a ceiling for the fast methods. The fast methods themselves do not use it.

## 8. Fast methods improve a plan step by step

3:23 to 4:00, Anuza Akturina

For large events the exact solver is too slow, so we improve a plan step by step. Greedy seats one household after another. Annealing tries a random swap and sometimes accepts a worse plan, so it can leave a dead end. Tabu takes the best of all swaps and forbids going back. [point at the results] With one hundred guests annealing already beats the exact solver, in under a second. No plan broke a rule.

## 9. At the Final we show large events

4:00 to 4:18, Anuza Akturina

Today we showed the problem, the data, the model and a working prototype. At the Final we show how the methods behave on large events, the guest form, re-planning after cancellations, and the limits of our approach.

## 10. Each of us is responsible for one part

4:18 to 4:45, Rassul Aidarkhanov

Each of us is responsible for one part and answers questions about it. Alisher: the problem, data and weights. Dias: the model and exact solver. Anuza: the fast methods and experiments. I am responsible for the prototype, tests and live demo. The code was prepared with the AI assistant Claude Code from our specification.

## 11. Now we show the prototype live

4:45 to 4:56, Rassul Aidarkhanov

Now live. We seat sixty guests with annealing, then with the exact solver. Then all six methods solve the same event.

## After the talk

Live demo: about 2 minutes, Rassul Aidarkhanov, script in docs/DEMO_ENDTERM.md.

## Likely questions

**How does CP-SAT work inside?** It combines constraint propagation with a SAT solver that learns from dead ends, and it uses linear relaxations for the ceiling. Eight workers search with different strategies and share what they find.

**Do all your methods use CP-SAT?** No. Only the exact method does. Greedy, annealing and tabu are separate programs. CP-SAT gives the ceiling that tells us how good their plans are.

**Why not use CP-SAT for every event?** Its search grows exponentially. With 100 guests the gap is still 12% after 15 seconds, and annealing finds a better plan in under a second.

**How do you know that the programs are correct?** On 30 small events the exact solver equals trying every plan. A checker that shares no code with the solvers scores every plan again.

**Why is greedy worse than the manual rule?** With 60 guests greedy reaches 609 points and the manual rule 782. Almost all pairs share something, for example a language. So greedy fills open tables with slightly suitable guests and mixes families. The manual rule seats kin group after kin group.

**Why is one table empty in the demo?** There are 70 seats for 60 guests, and the score does not reward equal tables. Balancing the tables is an open point.

**Where do the weights come from?** They are our own choice. No organizer has checked them yet.

**Is the data real?** No. A generator creates every event from a size and a seed.

**Who did what?** Answer in your own words and truthfully. The slide says what each of us is responsible for, and that the code was prepared with Claude Code.
