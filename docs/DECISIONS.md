

## Rule constructor (after the Endterm)

The instructor found the fixed weights too simple and asked for a tool with which the organizer
chooses. See docs/RULES.md.

| Decision | Reason |
|---|---|
| The organizer's rules are data (`EventPreferences`), not code | One file can be saved, loaded and compared in experiments. |
| The classic set gives exactly the old instance | All results of the report stay valid. A test compares the old and the new pair values; `make repro` still reproduces the stored objectives. |
| Every rule is points or "always" | The organizer understands both; in the model they are pair weights, penalties, units, conflicts and fixed or banned seats, which every solver already handles. |
| A kids' table is a ban, not a fixed seat | A child may sit at any kids' table and an adult at none. The instance got a list of banned person-table pairs; the checker reports a broken ban. |
| Group rules can only be soft | "All in-laws always apart" would usually leave no plan. Hard rules exist for families, children and named guests. |
| Points of a pair are added | A specific rule does not override a general one; the sum is easier to explain and to check. |
| A guest is found by code or by a name that only one guest has | The organizer thinks in names; files of the experiments keep codes. |
| The guest form cannot set name, gender, spouse or "honoured" | These columns belong to the organizer's list. |
| The rule study uses the organizer's lists (`make_invited`), not the benchmark events | Only these lists have spouses, children, honoured guests and kids' tables, which the rules need. The main benchmark is unchanged. |
| The same three ready sets in the page and in the study | What the organizer can load is what was measured. |
| The effect of a rule is counted in the plan (`kept`), not read from the score | The score mixes all rules; the organizer asks whether a wish was followed. The page and the study use the same function. |
| The slider study scores every plan with the classic rules too | Otherwise plans made for different points cannot be compared. |
