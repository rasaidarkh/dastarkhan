# Live demo for the Final, 2 minutes, Rassul Aidarkhanov

The demo shows what changed after the Endterm review: the organizer keeps the guest list and
chooses the rules. Everything happens on one page.

Before the talk: start the page in PowerShell, open http://localhost:8501, press Solve once and
click the Guests tab again. Leave the data on "Invited list, 60 guests", the method on Simulated
annealing and the seed on 1.

```
.venv\Scripts\python -m streamlit run app/streamlit_app.py
```

| Time | Do | Say |
|---|---|---|
| 0:00 | Guests tab, scroll the list a little | "This is the page of the organizer. Here is the guest list: sixty invited guests with names, husband and wife, children and honoured guests. The organizer can change every cell." |
| 0:20 | Rules tab | "Here the organizer says what matters. Every rule either gives points or always holds. We start with a classic toi: every side sits together." |
| 0:35 | Solve. The Seating tab opens. Point at Violations, then at the pink table | "Sixty guests in about a second, no rule is broken. Pink are the in-laws: they sit together at one table." |
| 0:55 | Rules tab. Start from: "In-laws mixed with the hosts". Solve | "Now the organizer wants the in-laws to meet the relatives of the hosts. The same guests, new rules." |
| 1:10 | Point at the pink dots, then scroll to "How the rules were kept" | "The in-laws are spread over the hall, at most three at one table. Husband and wife sit together: eighteen of eighteen." |
| 1:30 | Rules tab. Children under 18: "At a kids' table". Solve | "One more wish: the children get their own table." |
| 1:40 | Point at table K01, then at "Where the points come from" | "Five of five children sit at the kids' table. This rule always holds, the others give points. And the page shows where the points come from." |

Numbers to expect with seed 1:

| Step | Objective | How the rules were kept |
|---|---|---|
| Classic toi | 933.7 | 0 violations; husband and wife 18 of 18 |
| In-laws mixed with the hosts | 918.3 | largest group of kudalar 3 of 12; husband and wife 18 of 18 |
| the same with a kids' table | 823.7 | children at a kids' table 5 of 5; households at one table 15 of 18 |

The objective falls from step to step. That is expected: every new wish takes something from the
old ones. The three families with children are no longer whole, because the children moved.

Only if somebody asks, after the talk:

- **Compare tab**, "Compare all methods": about 12 seconds. With the rules of the last step:
  random 478, greedy 560, manual rule 624, exact 769 after 10 seconds, annealing 824, tabu 829.
  The exact solver can differ by a few points from run to run.
- **200 guests**: data "200 guests", Solve: about 2 seconds, objective 3884.3.
- **Re-plan tab**: choose four guests who cancel, press Re-plan: only a few guests move.
- **Guest form** (`python -m api.server run`): guests can still answer by a personal link. For
  the Final the organizer enters the list, as the review suggested.

If something fails: show `figures/guest_list_page.png`, `figures/rules_page.png` and
`figures/seating_names.png` and tell the same story.
