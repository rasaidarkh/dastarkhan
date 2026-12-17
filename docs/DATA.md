# Data

All data is synthetic. `data/generator.py` creates it from a size and a seed; every number below is
a constant at the top of that file. None of these shares was measured at a real event. They are our
assumptions and should be replaced when a real guest list becomes available.

## Files

`data/main/` holds one instance per size for demos. The experiments create their instances in memory.

| File | Columns |
|---|---|
| people.csv (toi) | guest_id, attending, companions, language, kin_group, age_group, household_id, sit_with, avoid |
| people.csv (conference) | attendee_id, organization, role, topics, session_track, goal, language |
| tables.csv | table_id, capacity, prestige (1 = head table) |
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
- Children are not modelled.
- Guests may answer strategically, for example by naming popular guests.
