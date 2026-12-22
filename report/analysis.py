"""Sections 7 to 10, references and appendix. Numbers come from facts.py."""

from experiments.common import ROOT
from experiments.facts import (
    RULE_SETS,
    Summary,
    checked_plans,
    colleague_pairs,
    field_shares,
    largest_always_proven,
    option_gap,
    read,
    reduced_exact_behind,
    replanning_table,
    response_shares,
    rule_set_plans,
    rule_set_table,
    rule_strength_table,
    runs_without_plan,
    sensitivity_table,
    sparsification_table,
    time_limit_gap,
)
from experiments.team import TEAM
from report.doc import Report
from slides.build import PARTS

FIGURES = ROOT / "figures"
NAMES = {"cpsat": "CP-SAT", "sa": "Annealing", "tabu": "Tabu", "manual_rule": "Manual rule",
         "greedy": "Greedy", "random": "Random"}  # fmt: skip
MODES = {"event": "Toi", "conference": "Conf."}


def write(r: Report, facts: Summary) -> None:
    benchmark(r, facts)
    exact_solver(r)
    input_value(r)
    conference(r, facts)
    replanning(r)
    rule_sets(r)
    analysis(r, facts)
    limitations(r)
    conclusion(r, facts)
    references(r)
    appendix(r)


def benchmark(r: Report, facts: Summary) -> None:
    r.heading("7. Results")
    r.heading("7.1 Quality and runtime", 2)
    rows = [("Mode, people", *NAMES.values(), "SA time, s")]
    for mode, label in MODES.items():
        for n in facts.sizes(mode):
            cells = []
            for m in NAMES:
                mean, sd = (100 * facts(mode, n, m, f"share_of_best_{k}") for k in ("mean", "std"))
                cells.append("no plan" if mean != mean else f"{mean:.1f} ± {sd:.1f}")
            rows.append((f"{label} {n}", *cells, f"{facts(mode, n, 'sa', 'runtime_s_mean'):.1f}"))
    r.text(f"""All {checked_plans()} plans of the benchmark passed the independent checker without a
        broken rule. Table 3 and Figure 1 show the quality, Figure 2 the runtime. CP-SAT returned no
        plan in {runs_without_plan()} of its 15 runs with 1,000 guests; its mean there covers the other runs.
        Random seating can be negative at a conference, because colleagues at one table cost points.""")
    r.table(
        "Quality in percent of the best known plan, mean ± standard deviation over 15 runs.",
        rows,
        (2.2, 2.2, 2.2, 2.2, 2.2, 2.2, 2.4, 1.5),
        1,
        may_break=True,
    )
    worst = min(
        100 * facts(m, n, "sa", "share_of_best_mean") for m in MODES for n in facts.sizes(m)
    )
    r.text(f"""Annealing is the most reliable method. Its mean quality never falls below
        {worst:.1f}% of the best known plan. CP-SAT is the best method up to 60 guests and equal to
        annealing at 100. Then it falls behind. Its rise at 500 guests has a technical reason: above
        200 people it uses the reduced model. With 1,000 guests it never improves on its greedy
        starting plan. The mean distance of annealing to the proven upper bound is
        {100 * facts("event", 1000, "sa", "gap_to_bound_mean"):.0f}% at 1,000 guests and
        {100 * facts("conference", 400, "sa", "gap_to_bound_mean"):.0f}% at 400 conference
        participants. At conferences with 40 people it is
        {100 * facts("conference", 40, "sa", "gap_to_bound_mean"):.0f}%: the bound is loose there and
        proves little.""")  # fmt: skip
    r.figure(FIGURES / "quality.png", "Quality by number of people.", 13.5,
             "Line charts of quality against the number of people for six methods")  # fmt: skip
    r.figure(FIGURES / "runtime.png", "Mean runtime by number of people.", 13.5,
             "Line charts of runtime on a log scale for six methods")  # fmt: skip


def exact_solver(r: Report) -> None:
    r.heading("7.2 Where the exact solver stops", 2)
    gap, big, limit = option_gap("event", 100), option_gap("event", 200), time_limit_gap()
    r.text(f"""In a separate study with three instances per size, CP-SAT proved every optimum up to
        {largest_always_proven("event")} toi guests but only up to
        {largest_always_proven("conference")} conference participants. Figure 3 shows what each
        technique adds. With 100 guests, the plain model leaves a gap of {gap["none"]:.0f}%. The
        capacity cuts alone reduce it to {gap["cuts"]:.0f}%. With 200 guests the gaps are
        {big["none"]:,.0f}% and {big["cuts"]:.0f}%. More time helps little: four minutes instead of
        one reduce the mean gap at 100 guests from {limit["event", 60]:.1f}% to
        {limit["event", 240]:.1f}%, and no run reached a proof.""")
    r.figure(FIGURES / "cpsat_options.png", "Effect of each technique on the gap of CP-SAT.", 13.5,
             "Dot plot of the gap for six model variants at 100 and 200 guests")  # fmt: skip


def input_value(r: Report) -> None:
    r.heading("7.3 Value of the form and missing answers", 2)
    s, known, unknown = field_shares(), response_shares(True), response_shares(False)
    r.text(f"""Figure 4 uses tois with 200 guests and annealing. We planned with only part of the
        form and scored the plan with the complete data. Households alone give
        {s["household"]:.0f}% of the full quality, the level of random seating. The kin group adds
        most of the value and reaches {s["+ kin group"]:.0f}%. Age adds about
        {s["+ age"] - s["+ kin group"]:.0f} points, language and wishes about one point each.""")
    r.figure(FIGURES / "self_service.png",
             "Quality with part of the form (left) and with missing answers (right).", 15.5,
             "Bar chart of form fields and line chart of response rates")  # fmt: skip
    r.text(f"""If 30% of guests do not answer, quality falls to {unknown[0.7]:.0f}%. If the organizer
        fills in the kin group of the silent guests, it stays at {known[0.7]:.0f}%.""")


def conference(r: Report, facts: Summary) -> None:
    r.heading("7.4 Conference: before and after", 2)

    def both(column: str) -> list[float]:
        return [facts("conference", 200, m, column) for m in ("manual_rule", "sa")]

    mean, worst, pairs = (
        both(f"{c}_mean") for c in ("mean_satisfaction", "min_satisfaction", "same_group_pairs")
    )
    r.text(f"""With 200 people at 28 tables the usual rule and the optimized plan show a trade-off
        (mean of 15 runs). The manual rule separates colleagues almost perfectly: {pairs[0]:.1f} pairs
        of colleagues share a table, out of {colleague_pairs(200):.0f} possible ones. But tablemates
        have little in common: mean satisfaction is {mean[0]:.0%}, and {worst[0]:.0%} for the least
        satisfied person. Annealing raises these values to {mean[1]:.0%} and {worst[1]:.0%} and
        accepts {pairs[1]:.1f} pairs of colleagues.""")


def replanning(r: Report) -> None:
    r.heading("7.5 Re-planning on the day", 2)
    d = replanning_table()
    labels = {"0.0": "0%", "0.05": "5%", "0.1": "10%", "0.2": "20%", "new plan": "new plan"}
    rows = [("Guests who may move", *labels.values())]
    rows.append(("Guests moved", *(f"{d.moved[k]:.0f}" for k in labels)))
    rows.append(("Quality, % of new plan", *(f"{d.share[k]:.1f}" for k in labels)))
    r.table("200 guests, about 10% cancel and 5% arrive late, mean of 5 events.", rows,
            (4, 2, 2, 2, 2, 2), 1)  # fmt: skip
    r.text(f"""Moving {d.moved["0.05"]:.0f} guests recovers {d.share["0.05"]:.0f}% of the quality of a
        completely new plan (Table 4). A new plan would move {d.moved["new plan"]:.0f} guests.""")


def rule_sets(r: Report) -> None:
    r.heading("7.6 Rules of the organizer", 2)
    big, small, slider = rule_set_table(200), rule_set_table(60), rule_strength_table()
    classic, mixed, meet = RULE_SETS
    rows = [("Set of rules", "Pairs with a penalty", "Largest group of in-laws at a table",
             "Children at kids' tables", "Whole households", "CP-SAT gap, 60 guests",
             "CP-SAT gap, 200 guests")]  # fmt: skip
    for rules, label in RULE_SETS.items():
        t = big.loc[rules]
        rows.append((
            label.split(":")[0],
            f"{t.penalty_pairs:,.0f}",
            f"{t.in_laws_largest:.1f} of {t.in_laws:.0f}",
            f"{t.children_kids_table:.0f}%",
            f"{t.households:.0f}%",
            f"{small.loc[rules, 'cpsat_gap']:.0f}%",
            f"{t.cpsat_gap:.0f}%",
        ))  # fmt: skip
    r.text(f"""We seated the same lists under the three sets of rules. All {rule_set_plans()} plans
        passed the checker without a broken rule. Table 5 shows the plans of annealing for 200
        guests. With the classic rules a full table of {big.loc[classic, "in_laws_largest"]:.0f}
        in-laws forms. When in-laws lose points among themselves, their largest group has
        {big.loc[mixed, "in_laws_largest"]:.1f} people. The rule of the kids' table always holds, so
        every child sits there, and the households of these children are no longer whole. Without
        this rule the kids' tables are ordinary tables. Husband and wife share a table in every
        plan.""")
    r.table(
        "Three sets of rules, 200 guests, mean of 5 lists. Plans of annealing; gaps of CP-SAT after 60 s.",
        rows,
        (3.3, 1.9, 2.8, 2.3, 2.2, 2.2, 2.3),
        1,
    )
    r.text(f"""Figure 5 (left) compares the methods. Annealing gives the best plan for every list
        with 200 guests. The manual rule seats family by family and falls from
        {big.loc[classic, "manual_rule"]:.0f}% to {big.loc[meet, "manual_rule"]:.0f}% when the rules
        ask for mixing. Greedy rises from {big.loc[classic, "greedy"]:.0f}% to
        {big.loc[meet, "greedy"]:.0f}%: its habit of mixing families is now wanted. Figure 5 (right)
        moves one slider. Without points, {slider.near[0]:.0f}% of the elders sit at the front tables;
        with our default of 2 points, {slider.near[2]:.0f}%; with 8 points, {slider.near[8]:.0f}%.
        More points add nothing, because the front tables are then full of elders and their
        families.""")
    r.figure(FIGURES / "rule_sets.png",
             "Quality of the methods under three sets of rules (left) and the effect of one slider "
             "(right), 200 guests.", 15.5,
             "Dot plot of six methods under three sets of rules and line chart of one slider")  # fmt: skip


def analysis(r: Report, facts: Summary) -> None:
    r.heading("8. Analysis")
    sparse, weights = sparsification_table(), sensitivity_table()
    toi_groups = read("balance").query("mode == 'event'")
    groups = toi_groups.groupby("method").groups_per_table.mean()
    over = [100 * facts.gain("event", n, "sa", "manual_rule") for n in (30, 200, 1000)]
    r.text(f"""**Quality against runtime.** With 200 guests, annealing needs
        {facts("event", 200, "sa", "runtime_s_mean"):.1f} seconds and CP-SAT uses its full minute,
        yet annealing finds the better plan in every run. Tabu search is several times faster on
        small inputs. At conferences with up to 200 people, its quality does not differ
        significantly from annealing. For tois of 200 guests and more it is
        {100 * (1 - facts("event", 1000, "tabu", "share_of_best_mean")):.0f} to
        {100 * (1 - facts("event", 500, "tabu", "share_of_best_mean")):.0f}% worse.""")
    r.text(f"""**The manual rule is a strong baseline for tois.** Annealing improves it by
        {over[0]:.0f}% at 30, {over[1]:.0f}% at 200 and {over[2]:.0f}% at 1,000 guests. Greedy is worse
        than the manual rule at every toi size, which we did not expect. But {100 * toi_groups.pairs_with_value.mean():.0f}% of all
        pairs have some value, because they share at least a language or an age group. Greedy
        therefore fills an open table with slightly suitable guests instead of opening a table for the
        next family. Its tables mix {groups["greedy"]:.1f} kin groups on average, against
        {groups["manual_rule"]:.1f} for the manual rule and {groups["sa"]:.1f} for annealing. At conferences the order is
        reversed, because the manual rule looks only at organizations.""")
    share = read("sparsification_exact").groupby("k").objective.mean()
    r.text(f"""**Sparsification** helps one method and hurts the other. With the 20 strongest pairs per
        person, annealing keeps {sparse.loc[(200, "20"), "share"]:.1f}% of its quality at 200 guests
        and {sparse.loc[(1000, "20"), "share"]:.1f}% at 1,000. It gains no speed, because its gain table
        has the same size. CP-SAT changes from {share["all"]:,.0f} points with all pairs to
        {share["20"]:,.0f} with 20 pairs per person, on three events. So the reduced model would also have
        been the better choice at 200 guests. It still stays {reduced_exact_behind():.0f}% behind annealing there. We
        kept all pairs in the benchmark, because only the complete model gives a valid bound.""")
    noise = {m: weights.loc[(m, "none", 1.0), "people_moved"] for m in MODES}
    toi = weights.loc["event"]
    topic = weights.loc[("conference", "topic_overlap", 0.5)]
    r.text(f"""**Sensitivity to our weights.** We changed each weight by half and planned again. For
        tois, {toi.people_moved.min():.0f} to {toi.people_moved.max():.0f} of 200 guests change their
        table. But {noise["event"]:.0f} also change it when only the random seed changes, so many
        different plans are almost equally good. Measured with the original weights, the mean loss
        stays below {toi.loss.max() + 0.05:.1f}%. Only one weight matters clearly: halving the topic weight
        at a conference moves {topic.people_moved:.0f} people, against a noise level of
        {noise["conference"]:.0f}, and costs {topic.loss:.1f}%.""")
    big, small, slider = rule_set_table(200), rule_set_table(60), rule_strength_table()
    classic, _, meet = RULE_SETS
    drift = max(abs(slider.value - 100))
    r.text(f"""**Rules change the difficulty, not the ranking.** Penalties make the exact model
        harder: a penalty needs the link z ≥ x + x − 1, which the relaxation satisfies cheaply. With
        60 guests the gap of CP-SAT after one minute grows from {small.loc[classic, "cpsat_gap"]:.0f}%
        with the classic set to {small.loc[meet, "cpsat_gap"]:.0f}% when everybody meets new people,
        and annealing is {big.loc[classic, "sa_behind_bound"]:.0f}% and
        {big.loc[meet, "sa_behind_bound"]:.0f}% below the bound at 200 guests. The order of the
        methods stays the same. The slider shows why a constructor is useful. Our default of 2 points
        for elders was too weak to bring most of them to the front, and we saw this only in the table
        of kept rules on the organizer page. Raising it costs almost nothing: measured with the
        classic rules, the plan keeps its value within {drift:.1f}%, the noise of the search. Many
        plans are almost equally good, and the rules choose among them.""")
    fair = read("fairness").groupby(["n", "goal"])[["objective", "min_satisfaction"]].mean()
    worst = fair.min_satisfaction * 100
    price = 100 * (1 - fair.objective[30, "fair"] / fair.objective[30, "total"])
    r.text(f"""**Fairness.** The total value can hide a lonely guest. We also maximized the satisfaction
        of the least satisfied guest. With 30 guests this minimum rises from {worst[30, "total"]:.0f}%
        to {worst[30, "fair"]:.0f}%, and the total value falls by {price:.0f}%. An organizer can choose
        between the two goals, but only at sizes that CP-SAT can handle.""")


def limitations(r: Report) -> None:
    r.heading("9. Limitations")
    d = read("balance")
    part = d[(d["mode"] == "event") & (d.method == "sa")]
    r.bullets([
        """**Synthetic data.** Real kin groups overlap and real conflicts cluster around a few people.
        All percentages above describe our generator, not real events.""",
        """**The ready sets of rules are our own choice.** The organizer can change every number, but
        no tamada, elder or family has reviewed the defaults. A high score is not proof that guests
        are happy.""",
        """**Points must be tuned by looking at the result.** A rule with few points can lose against
        the others, as the elders show. Rules that always hold can make an event impossible; the
        program then names the rule and stops.""",
        f"""**No balance between tables.** With 200 guests, annealing leaves {part["empty"].mean():.0f} of
        {part.tables.mean():.0f} tables empty on average and fills the others, like the manual rule. An
        organizer may prefer to spread the free seats.""",
        """**Quality is relative.** Above the sizes that CP-SAT can prove, the best known plan may not
        be optimal. The upper bound limits the possible error but does not remove it.""",
        """**CP-SAT depends on settings and machine.** We ran the exact series twice. In the first one,
        with symmetry breaking, no run with 1,000 guests returned a plan. We then tuned the settings
        on separate seeds and report the second series.""",
        """**Prototype.** The form runs on one computer without HTTPS. Whoever has a guest's link can
        answer for the guest.""",
    ])  # fmt: skip


def conclusion(r: Report, facts: Summary) -> None:
    r.heading("10. Conclusion and future work")
    r.text(f"""One model covers two opposite goals, keeping families together and mixing colleagues.
        For small events CP-SAT proves the best plan. For larger ones simulated annealing gives the
        best plans in seconds, {100 * facts.gain("event", 200, "sa", "manual_rule"):.0f}% above a careful
        manual rule at 200 guests. For self-service input, one answer matters most: the kin group. An
        organizer who knows it can plan well even when many guests stay silent.""")
    r.text("""The rule constructor answers the main remark of the Endterm review: the organizer, not
        the program, decides what a good plan is. New rules changed the plans as intended and did
        not change the ranking of the methods. The next steps are a pilot with a real guest list, a
        review of the ready sets by a tamada and by families, and a balance term in the objective.
        Adding a fairness term to annealing would make the fair goal available for large events.""")


def references(r: Report) -> None:
    r.heading("References")
    r.references([
        "M. Maulenkulov, “Сезон свадеб в разгаре: сколько стоит торжество в Казахстане в 2026 году” "
        "(Wedding season at its peak: what a celebration costs in Kazakhstan in 2026), NUR.KZ, "
        "7 August 2026. https://www.nur.kz/nurfin/rating/2409764-cezon-svadeb-v-razgare-skolko-"
        "stoit-torzhestvo-v-kazahstane-v-2026-godu/",
        "M. R. Garey, D. S. Johnson, L. Stockmeyer, “Some simplified NP-complete graph problems”, "
        "Theoretical Computer Science 1(3), 237–267, 1976. doi:10.1016/0304-3975(76)90059-1",
        "M. L. Bellows, J. D. L. Peterson, “Finding an optimal seating chart”, Annals of Improbable "
        "Research, 2012. Reprint: https://neatorama.com/2012/09/18/Finding-an-Optimal-Seating-Chart",
        "R. Lewis, F. Carroll, “Creating seating plans: a practical application”, Journal of the "
        "Operational Research Society 67(11), 1353–1362, 2016. doi:10.1057/jors.2016.34",
        "D. S. Johnson, C. R. Aragon, L. A. McGeoch, C. Schevon, “Optimization by simulated "
        "annealing: an experimental evaluation; Part I, graph partitioning”, Operations Research "
        "37(6), 865–892, 1989. doi:10.1287/opre.37.6.865",
        "F. Glover, “Tabu search, Part I”, ORSA Journal on Computing 1(3), 190–206, 1989. "
        "doi:10.1287/ijoc.1.3.190",
        "T. Lappas, K. Liu, E. Terzi, “Finding a team of experts in social networks”, Proc. KDD "
        "2009, 467–476. doi:10.1145/1557019.1557074",
        "Google, “CP-SAT Solver”, OR-Tools documentation. "
        "https://developers.google.com/optimization/cp/cp_solver",
    ])  # fmt: skip


def appendix(r: Report) -> None:
    r.heading("Appendix: contribution statement")
    r.text("""The team chose the problem, set the requirements, decided what to change after the
        Endterm review and presents the work. The program code, the
        experiment scripts and the drafts of this report and of the slides were written with the AI
        assistant Claude Code under the direction of the team. Each member is responsible for one
        part, explains it in the talk and answers questions about it.""")
    parts = {letter: [str(k) for k, p in enumerate(PARTS, 1) if p == letter] for letter in "ABCD"}
    rows = [("Member", "Student ID", "Responsible for", "Slides")]
    rows += [
        (m.name, m.id, m.area + (", " + m.modules if m.modules else ""),
         ", ".join(parts[m.speaker]) + (" and the live demo" if m.speaker == "D" else ""))
        for m in TEAM
    ]  # fmt: skip
    r.table("Responsibilities of the team members.", rows, (3.2, 2, 6.3, 3.5), 99)
