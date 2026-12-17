# Speaker notes

605 words for 5 minutes, about 121 words per minute. Square brackets are actions, not words.

| Speaker | Slides |
|---|---|
| Alisher Dautov | 1, 2, 3, 10 |
| Dias Yerlan | 4, 5, 6 |
| Anuza Akturina | 7, 8, 9, 11 |
| Rassul Aidarkhanov | 12 and the live demo |

## 1. Dastarkhan

0:00 to 0:07, Alisher Dautov

Good afternoon. We are team Dastarkhan. We let a computer decide who sits with whom.

## 2. Seating 300 guests by hand leads to mistakes

0:07 to 0:40, Alisher Dautov

Imagine a toi with three hundred guests and one spreadsheet. [point at table 7] Two people who do not speak to each other got the same table, and nobody noticed. At conferences it is the opposite: colleagues who meet every day end up side by side. Even a modest wedding costs four to five million tenge, without the menu and the rings. It should not fail because of a seating plan.

## 3. We cannot try every possible plan

0:40 to 1:10, Alisher Dautov

Why not simply try every plan? The number of plans is a one with 385 zeros. In two thousand twelve, two researchers gave a wedding with one hundred and seven guests to professional software. After thirty-six hours it had a good plan, but they reported no proof that it was the best. So we compare exact search with fast methods.

## 4. The program is not only for weddings

1:10 to 1:33, Dias Yerlan

This is not only about weddings. At a toi, guests fill in a link themselves. At a conference, we know the profiles and mix people by topic. In a class, tables become project teams. In a dormitory, they become rooms. We built and tested the first two.

## 5. Good neighbours bring points to the plan

1:33 to 2:00, Dias Yerlan

Every pair of people has a value: same family, same language, a personal wish. We maximize the total value of people who share a table. [point at the tables] Three rules are never broken: no table is overfilled, a household stays together, and people in conflict are apart. This is graph partitioning, a problem known to be hard.

## 6. One extra rule helped the exact solver most

2:00 to 2:34, Dias Yerlan

The exact solver returns a plan and a ceiling that no plan can beat. The gap between them shows how much could still be missing. [point at the first bar] With the plain model it is 429 percent. We added one rule: the neighbours of a guest must fit into the seats left at the table. Now it is 8 percent. Two textbook tricks, a starting hint and symmetry breaking, added nothing on top.

## 7. Fast methods improve a plan step by step

2:34 to 3:02, Anuza Akturina

For large events we improve a plan step by step. Annealing tries a random swap and sometimes accepts a worse plan, so it can leave a dead end. Tabu takes the best of all swaps and forbids going back. [point at the numbers] A separate checker found no broken rule. On small events the exact solver agrees with trying every plan.

## 8. From 200 guests on, annealing is the best

3:02 to 3:34, Anuza Akturina

[left chart] One hundred percent is the best plan any method found. The exact solver wins up to sixty guests. From one hundred on, annealing is as good or better. At two hundred it beats a careful manual rule by 19 percent. [right chart] The exact solver uses its full minute. Annealing needs 11 seconds for a thousand guests, and at most 8 percent can be missing.

## 9. The family side is the most important answer

3:34 to 3:58, Anuza Akturina

What do we need to ask the guests? [left chart] The household alone gives 46 percent of the quality, like random seating. With the family side it is 91. [right chart] If thirty percent do not answer, we lose 13 percent, but only 3 if the organizer fills in the family side.

## 10. It works for conferences too

3:58 to 4:21, Alisher Dautov

The same engine seats a conference with two hundred people. The usual rule only spreads colleagues. Then tablemates share little: 17 percent of the best possible match. Our plan reaches 80. It has a price: 10 pairs of colleagues sit together instead of 2, out of about 850.

## 11. The program works, but we need real data

4:21 to 4:47, Anuza Akturina

What can we not promise yet? All our data is generated. The weights are our own choice, and no elder has checked the kinship rules. The score ignores table size, so some tables stay empty. Next, we want a pilot with real invitations, advice from a tamada, and a balance between tables.

## 12. Now we show it live with 200 guests

4:47 to 5:00, Rassul Aidarkhanov

Now live. One guest fills in the form. We seat two hundred guests. Then four people cancel, and we repair the plan without moving everybody.

## After the talk

Live demo: 2 minutes, Rassul Aidarkhanov, script in docs/DEMO.md.

Questions: 2 minutes. Slides A1 to A6 are backup.

## Likely questions

**Why does the exact solver get better again at 500 guests?** Above 200 people it uses only the 20 strongest pairs per person. The smaller model is easier to search. It would also help at 200 guests (slide A3), but the plans stay 3% behind annealing.

**Why not give the exact solver more time?** We tried four minutes instead of one. With 100 guests the gap falls only from 6.0% to 5.7%.

**How do you know that the programs are correct?** On 30 small events the exact solver equals trying every plan. A checker that shares no code with the solvers scores every plan again.

**Where do the weights come from?** They are our own choice. If any toi weight changes by half, the new plan loses on average at most 0.7%, measured with the original weights. So the result does not depend much on them.

**Why is greedy worse than the manual rule?** Greedy reaches 56% and the manual rule 84% at 200 guests. Almost all pairs share something, for example a language. So greedy fills open tables with slightly suitable guests and mixes families. The manual rule seats family by family.

**Is the data real?** No. Everything is generated; the assumptions are on slide A6.
