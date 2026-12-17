"""All pair weights and seat bonuses. Nothing else in the project invents a weight.

Weights are configured in points and stored as integers in 1/1000 of a point, so every solver
(including CP-SAT, which only accepts integers) optimizes exactly the same number.
"""

from dastarkhan.config import ConferenceWeights, EventWeights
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


def elder_seat_bonus(prestige: int, worst_prestige: int, w: EventWeights) -> int:
    """Full bonus at prestige 1, falling linearly to 0 at the least prestigious table."""
    if worst_prestige == 1:
        return 0
    return scaled(w.elder_prestige * (worst_prestige - prestige) / (worst_prestige - 1))
