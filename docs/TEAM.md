# Team

| Member | Student ID |
|---|---|
| Rassul Aidarkhanov | 26MD0216 |
| Anuza Akturina | 26MD0217 |
| Alisher Dautov | 26MD0233 |
| Dias Yerlan | 26MD0236 |

The report and the slides take names, IDs and areas from `config/team.yaml`.

Parts of the talk at the Final. To swap them, change the letters in `config/team.yaml` and this
table, then run `make report` and `make slides`. Everybody must be able to explain the own part
and answer questions about the whole project.

| Speaker | Who | Slides | Area | What to be able to explain |
|---|---|---|---|---|
| A | Alisher Dautov | 1 to 3 | Problem, data, rules of the organizer (`preferences.py`, `weights.py`, `data/generator.py`) | what a rule is, points or always, the three ready sets |
| B | Dias Yerlan | 4 and 5 | Model and exact solver (`cpsat.py`, `units.py`) | how a rule becomes a pair value or a constraint, the capacity cut, the bound |
| C | Anuza Akturina | 6 to 8 | Fast methods and experiments (`sa.py`, `tabu.py`, `experiments/`) | why worse moves are accepted, the results under three sets of rules |
| D | Rassul Aidarkhanov | 9 to 11 and the live demo | Prototype and tests (`app/`, `api/`, `tests/`) | how we know that the result is correct, what the page shows |
