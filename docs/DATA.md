# Data

All data is synthetic. `data/generator.py` creates it from a size and a seed; every number below is
a constant at the top of that file. None of these shares was measured at a real event. They are our
assumptions and should be replaced when a real guest list becomes available.

## Files

`data/main/` holds one instance per size for demos. The experiments create their instances in memory.

| File | Columns |
|---|---|
| people.csv (toi) | guest_id, attending, companions, language, kin_group, age_group, household_id, sit_with, avoid; in the organizer's own list also name, gender, spouse, honoured |
| people.csv (conference) | attendee_id, organization, role, topics, session_track, goal, language |
| tables.csv | table_id, capacity, prestige (1 = head table), kids (a children's table, optional) |
| rules.csv | rule, a, b |

Lists inside a cell are separated by `;`. Allowed values are defined in `dastarkhan/schemas.py`.

## Toi

| Assumption | Value |
|---|---|
| Table size, spare seats | 10 people, 10% |
| Household size 1 / 2 / 3 / 4 / 5 | 34 / 40 / 13 / 9 / 4% |
| Kin groups | ozhurty 28, nagashy 18, kudalar 18, friends 14, colleagues 10, schoolmates 8, other 4% |
| One form for the whole household | 30% of households with several people |
| Age not given | 10% |
| Guests with wishes | 35%, one to three wishes, 85% of them inside the own kin group |
| Conflicts | 3 per 100 guests, 80% confirmed by the organizer |
| Language inside a household | the same for everybody |
| Table ranks | one head table, then rings of about 20%, 40% and 40% of the tables |

## Toi, the organizer's own list

`data/main/toi_invited_60` is a list as an organizer would write it: every person is a row with a
name. `make_invited` in the generator creates it. The names are invented: common first names and
surnames combined at random. The experiments of the report do not use this list.

| Assumption | Value |
|---|---|
| Households | the same sizes as above; the first two members are husband and wife |
| Children under 18 | 60% of the third and later members of a household |
| Honoured guests | 6% of the adults in couples and of single guests |
| Wishes known to the organizer | 15% of the adults, one wish each |
| Kids' tables | one seat for every child, besides the ordinary tables |

## Conference

| Assumption | Value |
|---|---|
| Table size, spare seats | 8 people, 10% |
| Organizations | one per 6 people; size falls with the square root of the rank |
| Roles | attendee 78, speaker 10, sponsor 6, moderator 3, organizer 3% |
| Topics | one to five of 20; 70% come from the person's own track |
| Panel tables | 20% of the tables get one fixed speaker or moderator |
| Conflicts | 1 per 100 people |

## How this could be wrong

- Real kin groups overlap: one person can be a relative and a colleague.
- Real conflicts cluster around a few people; ours are spread at random.
- Children exist only in the organizer's own list, not in the forms of the experiments.
- Guests may answer strategically, for example by naming popular guests.
