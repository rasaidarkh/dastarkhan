# Speaker notes for the Endterm

505 words and a live demo, about 4:25 of the 5 minutes. Square brackets are actions, not words.

| Speaker | Slide | Responsible for |
|---|---|---|
| Alisher Dautov | 1 to 3 | Problem, data and weights |
| Dias Yerlan | 4 | Model and exact solver (CP-SAT) |
| Anuza Akturina | 5 | Fast methods and experiments |
| Rassul Aidarkhanov | the live demo, then 6 | Prototype, tests and live demo |

## 1. Dastarkhan

0:00 to 0:04, Alisher Dautov

Good afternoon. We are team Dastarkhan. This is our progress.

## 2. The problem: seating a large event by hand

0:04 to 0:44, Alisher Dautov

We solve one question: who sits with whom at a large event. Today organizers do it by hand in a spreadsheet. [point at table 7] Here two guests who do not talk to each other got the same table, and nobody noticed. At a conference it is the opposite: colleagues sit together again instead of meeting new people. And we cannot simply try every plan. For three hundred guests the number of plans is a one with 385 zeros. So we need optimization.

## 3. Synthetic data generation

0:44 to 1:12, Alisher Dautov

We have no real guest list yet, so we generate the test events. [point at the diagram] The input is the size of the event and a random seed. The generator creates the guests, their wishes and conflicts, and the tables. Then the data is validated and saved as CSV files, ready for the solvers. So every test can be repeated.

## 4. Approach: exact for small, fast for large

1:12 to 2:15, Dias Yerlan

Why this approach? First, the model. Every pair of guests at one table brings points: the same family side, a common language, a personal wish. Three rules are never broken: no table is overfilled, a household stays together, and people in conflict sit apart. [point at the formula] We maximize the total. [point at the table] This task is NP-hard, so we use two kinds of methods. The exact solver, CP-SAT from Google, finds the best plan and proves it, but only for small events: thirty guests take about 1 second, sixty are not finished after 15. The fast methods, annealing and tabu, improve a plan step by step. They give no proof, but they seat a hundred guests in under a second. The exact solver gives the ceiling that tells us how good they are.

## 5. Done so far: six methods and a prototype

2:15 to 3:00, Anuza Akturina

What is done so far? Besides the generator, we have six methods: the exact solver, annealing, tabu, greedy and two baselines, a manual rule and random seating. A separate checker and automatic tests verify every plan. And we have a prototype. [point at the chart] This is a first result for a toi with a hundred guests. Random seating gives about 950 points and a careful manual rule 1,410. Annealing reaches 1,830 in under a second, more than the exact solver after 15 seconds. No plan breaks a rule. Now we show the prototype.

## Live demo

3:00 to 3:43, Rassul Aidarkhanov

This is the organizer page with a generated toi: sixty guests and seven tables. [press Solve] Annealing seats them in half a second. Colours are family sides, and no rule is broken. [tab Compare, press Compare all methods] Now six methods solve the same event. [wait for the table] Random seating gives 467 points, the manual rule 800, annealing and tabu about 1,095.

## 6. Before the Final: who does what

3:43 to 4:25, Rassul Aidarkhanov

What remains before the Final? [point at the table] Alisher checks our weights with a person who has organized a toi, because so far they are our own choice. Dias adds a balance between tables to the model: today one table can stay empty. Anuza analyses the runs with up to a thousand guests. I change the guest form, so that guests type names instead of codes. And together we write the report. The code was prepared with the AI assistant Claude Code from our specification. Thank you.

The demo script with the numbers to expect is in docs/DEMO_ENDTERM.md.

## Likely questions

**Why did you choose this approach?** The task is NP-hard. An exact solver proves the best plan only for small events, so for large events we need fast methods. We keep both: the exact solver gives a ceiling that shows how good the fast plans are.

**Do all your methods use CP-SAT?** No. Only the exact method does. Greedy, annealing and tabu are separate programs.

**How does CP-SAT work inside?** It combines constraint propagation with a SAT solver that learns from dead ends, and it uses linear relaxations for the ceiling. Eight workers search with different strategies.

**How do you know that the programs are correct?** On 30 small events the exact solver equals trying every plan. A checker that shares no code with the solvers scores every plan again.

**Where do the weights come from?** They are our own choice. Checking them with an organizer is a task for the Final.

**Is the data real?** No. A generator creates every event from a size and a seed.

**Why is one table empty in the demo?** There are 70 seats for 60 guests, and the score does not reward equal tables. Balancing the tables is a task for the Final.

**Who did what?** Answer in your own words and truthfully. The last slide says what each of us is responsible for. The talk and the progress report say that the code was prepared with Claude Code.
