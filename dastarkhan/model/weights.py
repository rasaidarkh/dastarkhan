"""All pair weights and seat bonuses. Nothing else in the project invents a weight.

Weights are configured in points and stored as integers in 1/1000 of a point, so every solver
(including CP-SAT, which only accepts integers) optimizes exactly the same number.
"""

from collections.abc import Collection, Mapping

from dastarkhan.config import ConferenceWeights, EventWeights
from dastarkhan.preferences import EventPreferences
from dastarkhan.schemas import AttendeeRow, GuestRow

SCALE = 1000


def scaled(points: float) -> int:
    return round(points * SCALE)


def event_pair_weight(a: GuestRow, b: GuestRow, w: EventWeights) -> int:
    """Mode A: how much guests a and b gain from sharing a table."""
    points = 0.0
    if a.kin_group == b.kin_group and a.kin_group != "other":
        points += w.same_kin
    if a.age_group is not None and a.age_group == b.age_group:
        points += w.same_age
    known = a.language is not None and b.language is not None
    if known and (a.language == b.language or "kk_ru" in (a.language, b.language)):
        points += w.shared_language
    points += w.sit_with * ((b.guest_id in a.sit_with) + (a.guest_id in b.sit_with))
    return scaled(points)


def conference_pair_weight(a: AttendeeRow, b: AttendeeRow, w: ConferenceWeights) -> int:
    """Mode B: expected value of a conversation. The organization penalty is separate."""
    points = 0.0
    topics_a, topics_b = set(a.topics), set(b.topics)
    if topics_a and topics_b:
        points += w.topic_overlap * len(topics_a & topics_b) / len(topics_a | topics_b)
    if _hires(a, b) or _hires(b, a):
        points += w.hire_match
    if a.goal == b.goal == "partner":
        points += w.partner_match
    if a.session_track is not None and a.session_track == b.session_track:
        points += w.same_track
    return scaled(points)


def _hires(recruiter: AttendeeRow, candidate: AttendeeRow) -> bool:
    return recruiter.goal == "hire" and candidate.role == "attendee" and candidate.goal == "learn"


def organization_penalty(a: AttendeeRow, b: AttendeeRow, w: ConferenceWeights) -> int:
    return scaled(w.same_org_penalty) if a.organization == b.organization else 0


def seat_bonus(prestige: int, worst_prestige: int, points: float) -> int:
    """Full points at prestige 1, falling linearly to 0 at the least prestigious table."""
    if worst_prestige == 1:
        return 0
    return scaled(points * (worst_prestige - prestige) / (worst_prestige - 1))


def elder_seat_bonus(prestige: int, worst_prestige: int, w: EventWeights) -> int:
    return seat_bonus(prestige, worst_prestige, w.elder_prestige)


class PairScorer:
    """Mode A with the organizer's preferences: what two guests at one table are worth.

    With the classic preferences the value equals event_pair_weight. Other preferences can make
    it negative; then the pair is a penalty.
    """

    def __init__(
        self,
        prefs: EventPreferences,
        spouses: Collection[frozenset[str]] = (),
        named: Mapping[frozenset[str], float] | None = None,
    ) -> None:
        self.prefs = prefs
        self.sides: dict[frozenset[str], float] = {}
        for rule in prefs.sides:
            key = frozenset((rule.a, rule.b))
            signed = rule.points if rule.effect == "together" else -rule.points
            self.sides[key] = self.sides.get(key, 0.0) + signed
        self.spouses = frozenset(spouses)
        self.named = dict(named or {})  # two guest codes -> signed points

    def parts(self, a: GuestRow, b: GuestRow) -> dict[str, float]:
        """The points of the pair by reason, in the order in which they are added."""
        p, found = self.prefs, {}
        side = self.sides.get(frozenset((a.kin_group, b.kin_group)))
        if side:
            found["family side"] = side
        if p.same_age and a.age_group is not None and a.age_group == b.age_group:
            found["same age"] = p.same_age
        known = a.language is not None and b.language is not None
        if known and (a.language == b.language or "kk_ru" in (a.language, b.language)):
            found["common language"] = p.shared_language
        wishes = (b.guest_id in a.sit_with) + (a.guest_id in b.sit_with)
        if wishes:
            found["wishes of the guests"] = p.wishes * wishes
        if p.gender != "free" and a.gender is not None and a.gender == b.gender:
            found["same gender"] = p.gender_points if p.gender == "together" else -p.gender_points
        refusals = (b.guest_id in a.avoid) + (a.guest_id in b.avoid)
        if refusals:
            found["guests who would rather not"] = -p.avoid * refusals
        same_home = a.household_id is not None and a.household_id == b.household_id
        if p.households == "prefer" and same_home:
            found["household"] = p.household_points
        pair = frozenset((a.guest_id, b.guest_id))
        if p.spouses == "prefer" and pair in self.spouses:
            found["spouses"] = p.spouse_points
        if pair in self.named:
            found["named guests"] = self.named[pair]
        return {reason: points for reason, points in found.items() if points}

    def value(self, a: GuestRow, b: GuestRow) -> int:
        return scaled(sum(self.parts(a, b).values()))
