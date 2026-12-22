# The rule constructor

For a toi the organizer does not have to accept fixed weights. On the organizer page, tab **Rules**,
or in a YAML file, the organizer says who should sit with whom and how much it matters. The program
turns every rule into points or into a hard rule and seats the guests with the same methods as
before.

Code: `dastarkhan/preferences.py` (the rules as data), `dastarkhan/model/weights.py` (points of a
pair), `dastarkhan/adapters/event_rsvp.py` (hard rules, tables, the explanation of a plan).

## Soft and hard

A rule with **points** is soft: the plan gains the points when the rule is kept, or loses them
when a rule "apart" is broken. A rule marked **always** is hard: a plan that breaks it is not
accepted. Too many hard rules can leave no plan at all; then the page says so.

## Rules

| Rule | Choices | In the model |
|---|---|---|
| Family sides | for any two sides, also a side with itself: together or apart, with points | points or a penalty for every such pair at one table |
| Same age, common language | points | points for the pair |
| Men and women | no matter, mixed, separately, with points | penalty or points for a pair of the same gender |
| A guest's wish to sit with somebody | points | points for the pair, per wish |
| A guest's wish not to sit with somebody | points; 0 leaves a note for the organizer | penalty for the pair |
| Households | always together, preferably together with points, no matter | one block that moves as a whole, or points |
| Husband and wife | always together, preferably together, no matter | the same |
| Children under 18 | with their family, at a kids' table, anywhere | at a kids' table: children may sit only there and adults may not; brothers and sisters stay together |
| Guests of 56 and older, honoured guests | points | full points at the head table, falling to 0 at the last ordinary table |
| Named guests | together, apart or at a given table; always or with points | must-together, conflict, fixed seat, or points for the pair |

All points of a pair are added. For example, with "ozhurty together 3" and "men and women mixed 1"
two men of the father's side bring 3 - 1 = 2 points.

## Ready sets

| Set | What it does |
|---|---|
| Classic toi: every side together | the fixed weights of `config/default.yaml`; the result is identical to a run without rules |
| In-laws mixed with the hosts | in-laws lose 2 points among themselves and gain 2 with the father's and the mother's side; spouses always together; honoured guests near the head table |
| Everybody meets new people | no side among itself, men and women mixed, children at a kids' table, households only preferably together |

On the sample list of 60 invited guests the classic set seats 10 of the 12 in-laws at one table.
The second set spreads them over five tables, at most 3 at one table.

## What the page shows after Solve

- **Who sits where**: every table with the names of its guests.
- **How the rules were kept**: for example "Husband and wife at one table: 18 of 18".
- **Where the points come from**: the objective split by rule. The sum is the objective.

## The guest list

The organizer edits the list on the page or uploads it. Besides the columns of the guest form it
has a name, the gender, the spouse and a mark for honoured guests; a table can be marked as a
kids' table. Columns that point at other guests accept the code or the name.

## From the command line

```
python -m dastarkhan solve --mode event --people data/main/toi_invited_60/people.csv --tables data/main/toi_invited_60/tables.csv --rules data/main/toi_invited_60/rules.csv --preferences my_rules.yaml
```

The file is the one that the button "Download these rules" writes. A short example:

```yaml
sides:
- {a: kudalar, b: kudalar, effect: apart, points: 2}
- {a: kudalar, b: ozhurty, effect: together, points: 2}
shared_language: 1
spouses: always
children: kids_table
elders_near_head: 2
pairs:
- {a: Dana Mamyrova, b: Kairat Abenov, effect: apart}
```

## What the rules do: two experiments

`python -m experiments.studies rule_sets rule_strength` writes `results/final/rule_sets.csv` and
`rule_strength.csv`. Lists of 60 and 200 invited guests, five lists per size, all six methods.
All 180 plans are without a broken rule. Means for 200 guests:

| Set of rules | Pairs with a penalty | Largest group of in-laws at a table | Children at kids' tables | Annealing | Exact, 60 s | Manual rule |
|---|---|---|---|---|---|---|
| Classic | 0 | 10.0 of 34 | 15% | 100% | 77% | 86% |
| In-laws mixed with the hosts | 434 | 4.6 of 34 | 9% | 100% | 79% | 80% |
| Everybody meets new people | 1,102 | 3.6 of 34 | 100% | 100% | 79% | 59% |

The last three columns are the quality in percent of the best known plan. Without the rule of
the kids' table, the kids' tables are ordinary tables. Penalties make the exact model harder:
with 60 guests its gap after one minute is 7%, 7% and 13% for the three sets.

The second experiment moves one slider of the classic set, the points for an elder at the head
table, for 200 guests:

| Points | 0 | 1 | 2 | 3 | 4 | 6 | 8 | 10 |
|---|---|---|---|---|---|---|---|---|
| Elders at tables of rank 1 or 2 | 12% | 26% | 34% | 39% | 43% | 61% | 70% | 70% |
| Value by the classic rules | 99.5% | 99.9% | 100.0% | 100.2% | 100.1% | 100.0% | 100.1% | 100.4% |

So the default of 2 points is weak, and 8 points fill the front tables with elders and their
families. The value by the classic rules stays within the noise of the search: many plans are
almost equally good, and a rule chooses among them. Look at "How the rules were kept" after
every change of the points.

## Limits

- The points are still chosen by a person. The constructor moves this choice from us to the
  organizer; it does not say which points are right.
- Only "at one table or not" counts. Who sits next to whom at a table is not modelled.
- A guest can belong to one family side only.
- The conference mode still uses its fixed weights.
