"""Independent validator tests: hand cases, then a naive oracle on noisy random schedules."""

from collections import Counter
from random import Random

import pytest

from core import (
    Course, Department, ExamAssignment, Faculty, Room, Student, University, generate_university,
    make_example, validate_schedule,
)
from instances import STRESS
from reference import (
    LEGAL_SLOTS, SATURDAY_SLOTS, WEEKDAY_SLOTS, core_violations, random_schedule,
    reference_violations,
)


def compare(university, schedule, *, complete, allowed):
    result = validate_schedule(
        university, schedule, require_complete=complete, allowed_timeslot_ids=allowed,
    )
    expected = reference_violations(university, schedule, require_complete=complete, allowed=allowed)
    assert core_violations(result) == expected
    assert result.is_valid == (not expected)
    return expected


# --------------------------------------------------------------------------- level 1: calendar


def test_calendar_matches_specification():
    university, _ = make_example()
    assert university.all_timeslot_ids == frozenset(LEGAL_SLOTS)
    assert university.weekday_timeslot_ids == WEEKDAY_SLOTS
    assert len(WEEKDAY_SLOTS) == 38 and len(SATURDAY_SLOTS) == 8
    for slot in university.timeslots:
        assert (slot.day, slot.start_hour, slot.end_hour) == LEGAL_SLOTS[slot.id]
        assert slot.end_hour - slot.start_hour == 2
    assert [slot.id for slot in university.timeslots] == sorted(LEGAL_SLOTS)


@pytest.mark.parametrize("slot_id", sorted(set(range(-2, 60)) - set(LEGAL_SLOTS)))
def test_every_closed_slot_is_rejected_even_if_allowed(slot_id):
    university, _ = make_example()
    expected = compare(university, {3: ExamAssignment(slot_id, (0,))}, complete=False,
                       allowed=set(range(-2, 60)))
    assert set(expected) == {("disallowed_timeslot", 3, slot_id)}


@pytest.mark.parametrize("slot_id", sorted(LEGAL_SLOTS))
def test_every_legal_slot_follows_the_allowed_set(slot_id):
    university, _ = make_example()
    schedule = {3: ExamAssignment(slot_id, (0,))}
    for allowed in (WEEKDAY_SLOTS, LEGAL_SLOTS.keys(), {slot_id}, set(), [slot_id]):
        compare(university, schedule, complete=False, allowed=allowed)


# --------------------------------------------------------------------------- level 2: hand cases


def test_hand_built_mixed_violations():
    university = University(
        (Faculty(0, "F0", 2), Faculty(1, "F1", 1)),
        (Department(0, "D0", 0), Department(1, "D1", 1)),
        (Course(0, "A", 0, 1, 2), Course(1, "B", 0, 1, 2), Course(2, "C", 1, 1, 2),
         Course(3, "D", 1, 1, 2)),
        (Student(0, 0, 1, (0, 1)), Student(1, 1, 1, (2, 3)), Student(2, 1, 1, (2, 3))),
        (Room(0, "R0", 1), Room(1, "R1", 1), Room(2, "R2", 2)),
    )
    schedule = {
        0: ExamAssignment(0, (0,)),
        1: ExamAssignment(0, (1,)),        # student conflict with 0
        2: ExamAssignment(0, (0, 2)),      # room 0 clash with course 0, faculty 1 uses 2 rooms
        3: ExamAssignment(1, (2, 2)),      # duplicate room, capacity 2 is enough
    }
    expected = compare(university, schedule, complete=True, allowed=WEEKDAY_SLOTS)
    assert expected == Counter({
        ("student_conflict", frozenset((0, 1)), 0): 1,
        ("room_conflict", 0, 0): 1,
        ("invigilator_limit", 0, 1): 1,
        ("duplicate_room", 3, 2): 1,
    })


# --------------------------------------------------------------------------- level 3: random noise


ALLOWED_SETS = {
    "weekday": WEEKDAY_SLOTS,
    "all": frozenset(LEGAL_SLOTS),
    "saturday_only": SATURDAY_SLOTS,
}


@pytest.mark.parametrize("seed", range(40))
def test_example_university_random_schedules(seed):
    rng = Random(seed)
    university, _ = make_example()
    schedule = random_schedule(university, rng, coverage=0.8, slot_pool=rng.sample(sorted(LEGAL_SLOTS), 2),
                               max_rooms=2, noise=0.3)
    for allowed in ALLOWED_SETS.values():
        compare(university, schedule, complete=bool(seed % 2), allowed=allowed)


@pytest.mark.parametrize("seed", range(15))
@pytest.mark.parametrize("name", ["tiny", "small", "default", "scarce_invigilators", "few_small_rooms"])
def test_generated_instances_random_schedules(name, seed):
    rng = Random(seed)
    university = generate_university(STRESS[name], seed=seed)
    pool = rng.sample(sorted(LEGAL_SLOTS), rng.choice((1, 4, 20, 46)))
    schedule = random_schedule(
        university, rng, coverage=rng.random(), slot_pool=pool, max_rooms=4, noise=rng.choice((0, 0.1, 0.5)),
    )
    allowed = ALLOWED_SETS[rng.choice(sorted(ALLOWED_SETS))]
    compare(university, schedule, complete=rng.random() < 0.5, allowed=allowed)


@pytest.mark.parametrize("seed", range(2))
@pytest.mark.parametrize("name", ["crowded_cohorts", "large"])
def test_large_instances_random_schedules(name, seed):
    rng = Random(seed)
    university = generate_university(STRESS[name], seed=seed)
    schedule = random_schedule(university, rng, slot_pool=WEEKDAY_SLOTS, max_rooms=5, noise=0.05)
    compare(university, schedule, complete=True, allowed=WEEKDAY_SLOTS)
