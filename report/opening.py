"""Sections 1 to 6: everything that does not depend on the results."""

from experiments.facts import ways_to_split
from report.doc import Report


def write(r: Report) -> None:
    introduction(r)
    problem(r)
    related_work(r)
    data(r)
    methods(r)
    setup(r)


def introduction(r: Report) -> None:
    r.heading("1. Introduction")
    r.text("""A large celebration in Kazakhstan, a toi, seats several hundred guests at round
        tables of about ten. The organizer assigns them by hand, usually in a spreadsheet. The
        typical mistakes are known to every family: relatives are split, or two people in conflict
        share a table. A toi is also expensive. A 2026 review based on OLX Kazakhstan data puts
        even a modest wedding at 4 to 5 million tenge without menu and rings [1].""")
    r.text(f"""The number of plans explains why this is hard by hand. Three hundred guests can be
        split into thirty tables of ten in about 10 to the power of
        {ways_to_split(300, 30).removeprefix("10^")} ways. Conferences face the same task with the
        opposite wish: colleagues should not sit together, and strangers with common topics
        should.""")
    r.text("This project makes five contributions:")
    r.bullets([
        "One optimization model with two modes: event (toi) and conference.",
        """A rule constructor: the organizer states preferences as rules, each worth points or
        always kept, and the model is built from them.""",
        """A comparison of an exact solver, two metaheuristics and three baselines on synthetic
        data with 30 to 1,000 people, and under three different sets of rules.""",
        """A study of self-service input: which questions in an invitation form matter, and what
        happens when guests do not answer.""",
        """A working prototype: an organizer page with guest list, rules and seating, an answer
        form for guests, and re-planning after cancellations.""",
    ])  # fmt: skip


def problem(r: Report) -> None:
    r.heading("2. Problem and objective")
    r.text("""Input is a list of people, a list of tables with capacities, and a list of rules. The
        output assigns each person to one table. People who must sit together are merged into a
        unit u of size s(u). Table t has capacity c(t). The binary variable x(u,t) says that unit u
        sits at table t. The binary variable z(u,v,t) says that u and v both sit at table t. Each
        pair has a value w(u,v), which may be negative. A unit can also have a bonus b(u,t) for a
        table.""")
    r.table(
        "Complete model. The objective is max Σ w(u,v)·z(u,v,t) + Σ b(u,t)·x(u,t).",
        [
            ("Constraint", "Formula", "Purpose"),
            ("One table", "Σₜ x(u,t) = 1", "every unit sits exactly once"),
            ("Capacity", "Σᵤ s(u)·x(u,t) ≤ c(t)", "no table is overfilled"),
            ("Conflict", "x(u,t) + x(v,t) ≤ 1", "people in conflict are apart"),
            ("Fixed seat", "x(u,t*) = 1", "couple, panel speakers"),
            ("Banned table", "x(u,t) = 0", "children and kids' tables"),
            ("Link, w > 0", "z(u,v,t) ≤ x(u,t) and z(u,v,t) ≤ x(v,t)", "value only if both are there"),
            ("Link, w < 0", "z(u,v,t) ≥ x(u,t) + x(v,t) − 1", "a penalty cannot be avoided"),
            ("Capacity cut", "Σᵥ s(v)·z(u,v,t) ≤ (c(t) − s(u))·x(u,t)", "redundant, tightens the bound"),
        ],
        (2.2, 6, 4.6),
        99,
    )  # fmt: skip
    r.text("""**Event mode.** A pair earns 3 points for the same kin group, 1 for the same age group,
        1 for a common language, and 4 for each personal wish. A guest of 56 or older earns up to 2
        points near the head table. **Conference mode.** A pair earns up to 4 points for common
        topics (Jaccard similarity of the topic sets), and 1 point each for the same track, a hiring
        match and a partner match. Two people from one organization lose 3 points. These values are
        our own choice. Section 8 tests how much they matter.""")
    r.text("""**Rule constructor.** At the Endterm review the fixed weights were found too narrow:
        every organizer has own wishes. The weights of a toi are therefore data now. The organizer
        keeps the guest list with names and states preferences as rules (Table 2). A rule is either
        worth points, which puts it into the objective, or always holds, which makes it a
        constraint. Every rule becomes a part of the model above, so the solvers and the checker
        did not change, apart from the banned table. Three ready sets can be loaded, edited and
        saved as a file. *Classic* keeps every side together and equals the fixed weights.
        *In-laws mixed* takes 2 points from in-laws who sit among themselves and gives 2 points for
        an in-law next to a relative of the hosts. *Everybody meets* takes 1 point from every pair
        of one side, mixes men and women, and sends the children to a kids' table.""")
    r.table(
        "Rules of the constructor and what they become in the model.",
        [
            ("Rule", "Choices of the organizer", "In the model"),
            ("Two family sides, or one side with itself", "together or apart, points",
             "w(u,v) > 0 or w(u,v) < 0"),
            ("Same age, common language, men and women", "points; mixed or separately", "w(u,v)"),
            ("A guest's own wish: sit with, rather not", "points", "w(u,v) > 0 or w(u,v) < 0"),
            ("Household; husband and wife", "always, preferably (points), no matter",
             "one unit, or w(u,v)"),
            ("Children under 18", "with the family, kids' table, anywhere",
             "one unit, or banned tables"),
            ("Elders; honoured guests", "points near the head table", "b(u,t)"),
            ("Two named guests; a guest and a table", "together or apart, points or always",
             "w(u,v), one unit, conflict, fixed seat"),
        ],
        (5.6, 5.4, 5),
        99,
    )  # fmt: skip
    r.text("""Graph partitioning, splitting a weighted graph into parts of limited size, is a
        special case of this model and is NP-hard [2]. We therefore do not expect an exact method to
        work at every size.""")


def related_work(r: Report) -> None:
    r.heading("3. Related work")
    r.text("""Bellows and Peterson modelled their own wedding as an integer program [3]. With 107
        guests and 11 tables, a commercial solver ran for 36 hours. It returned a good plan, but no
        proof of optimality was reported. Lewis and Carroll studied seating plans for a commercial
        website [4]. They link the task to graph colouring and compare a heuristic with an integer
        program. Johnson et al. tested simulated annealing on graph partitioning, the core of our
        task [5]. Tabu search goes back to Glover [6]. Forming teams of experts is a related
        problem with a different goal: the team must cover required skills at low communication
        cost [7].""")
    r.text("""We add four things to this line of work: one model for two opposite social goals, rules
        that the organizer sets, an upper bound at every size, and a study of incomplete answers.""")


def data(r: Report) -> None:
    r.heading("4. Data and self-service input")
    r.text("""**All data is synthetic.** No real guest list was available. A generator creates an
        event from a size and a seed. Its assumptions were not measured at a real event; they are
        listed in `docs/DATA.md`. A toi has 10 seats per table and 10% spare seats. Households have
        1 to 5 people. Guests belong to seven kin groups, for example the mother's relatives
        (nagashy) and the in-laws (kudalar). About 35% of guests name one to three wishes. There are
        3 conflicts per 100 guests. A conference has 8 seats per table, one organization per 6
        people, and one to five topics per person out of 20. For the rule constructor a second
        generator writes the list of an organizer: invented names, gender, husband and wife,
        children under 18, honoured guests and kids' tables.""")
    r.text("""**Self-service input.** Each guest opens a personal signed link and fills in a short
        form: attendance, companions, language, kin group, age group and wishes. The form asks for
        consent and never for the names of companions. Answers are deleted 30 days after the event.
        A wish not to sit with somebody is a note for the organizer. It becomes a hard rule only
        when the organizer confirms it. The answers are exported as a table that the solver reads
        directly. The conference mode reads registration profiles instead.""")


def methods(r: Report) -> None:
    r.heading("5. Methods")
    r.heading("5.1 Exact solver", 2)
    r.text("""We use CP-SAT from Google OR-Tools [8]. It accepts integers only, so weights are stored
        in thousandths of a point. Four techniques were tested to make the model faster:""")
    r.bullets([
        """**Starting hint.** The solver starts from the greedy plan.""",
        """**Symmetry breaking.** Identical tables can be renamed without changing the value. A unit
        may open a table only if an earlier unit uses the previous identical table. The head table
        is not identical to the others and is left out. Including it would cut off optimal plans.""",
        """**Capacity cuts.** The neighbours of a unit must fit into the seats that remain at its
        table. Whole plans satisfy this anyway. Without the cut, the relaxation spreads each unit
        over all tables and collects almost every pair value.""",
        """**Sparsification.** Only the k strongest pairs per person stay in the model. The final
        plan is always scored with all pairs. A bound of the reduced model is not a bound for the
        full problem, so we do not report it as one.""",
    ])  # fmt: skip
    r.heading("5.2 Heuristics and baselines", 2)
    r.text("""**Greedy** seats units in the order of their total weight, each at the table with the
        highest gain. **Simulated annealing** starts from the greedy plan. It proposes a random move
        of one unit or a swap of two, and accepts a loss d with probability exp(−d/T). The start
        temperature accepts 80% of sampled losses, and T then falls geometrically. A table of gains
        makes scoring a proposal O(1) and applying it O(U) for U units. **Tabu search** scores all
        moves and swaps in each step, O(U² + U·T) for T tables, and takes the best one. A unit may
        not return to its old table for 25 steps, unless this gives a new best plan.""")
    r.text("""There are two further baselines. **Random** picks a random table with free seats. The
        **manual rule** copies a careful organizer. At a toi, elders get the first tables and then
        each kin group fills the next seats. At a conference, colleagues are dealt to different
        tables.""")
    r.heading("5.3 Bound at any size and re-planning", 2)
    r.text("""A unit can collect at most the value of its best partners for the free seats at the
        largest table. The sum over all units, halved, is an upper bound that takes milliseconds
        even for 1,000 people. We report the better of this bound and the one from CP-SAT.""")
    r.text("""After cancellations, guests keep their tables. Late guests go to the best free seats.
        Then a local search applies improving moves while at most a given number of guests change
        tables.""")


def setup(r: Report) -> None:
    r.heading("6. Experimental setup")
    r.text("""The main benchmark covers toi events with 30, 60, 100, 200, 500 and 1,000 guests and
        conferences with 40, 100, 200 and 400 people. Each size has five seeds and three sets of
        weights, which gives 15 runs per method and size and 900 runs in total. CP-SAT has 60
        seconds and 8 threads per run. It uses all pairs up to 200 people and the 20 strongest pairs
        per person above that. The heuristics use one thread and stop after a fixed number of steps,
        so a seed reproduces the plan. Parameters of all methods were tuned on seeds 101 to 103,
        which no reported result uses. The rule study seats organizer's lists of 60 and 200 guests
        under the three sets of rules: five lists per size and all six methods, 180 runs. A second
        study moves one slider, the points for elders near the head table, in eight steps.""")
    r.text("""Quality is the value of a plan divided by the best value any method found for the same
        input. Satisfaction is the value a person receives divided by the value of the best possible
        neighbours. An independent checker, which shares no code with the solvers, scores every plan
        and counts broken rules. We compare methods with paired Wilcoxon tests and the Holm
        correction. The 15 pairs per test share five sets of people, so they are not fully
        independent. The computer has an Intel Core Ultra 9 275HX with 24 cores and 64 GB of memory.
        We used Python 3.12 and OR-Tools 9.15.""")
