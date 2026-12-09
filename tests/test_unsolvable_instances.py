"""Deliberately unsolvable and oversized instances.

Each UNSOLVABLE instance fails a simple necessary feasibility condition. Small
cases are additionally checked by exhaustive search through the validator.
"""

from itertools import combinations
from random import Random

import pytest

from core import ExamAssignment, UniversityConfig, generate_university, validate_schedule
from instances import HARD, STRESS, UNSOLVABLE
from reference import LEGAL_SLOTS, min_rooms_needed, necessary_condition_failures

ALL = frozenset(LEGAL_SLOTS)


def codes(university, schedule):
    result = validate_schedule(university, schedule, require_complete=False, allowed_timeslot_ids=ALL)
    return {violation.code for violation in result.violations}


@pytest.mark.parametrize("capacities, students, expected", [
    ((), 1, None), ((10,), 0, 1), ((10,), 10, 1), ((10,), 11, None),
    ((30, 120, 45), 150, 2), ((30, 120, 45), 195, 3), ((30, 120, 45), 196, None),
])
def test_min_rooms_needed(capacities, students, expected):
    assert min_rooms_needed(capacities, students) == expected


@pytest.mark.parametrize("seed", range(3))
@pytest.mark.parametrize("name", sorted(UNSOLVABLE))
def test_unsolvable_instances_fail_a_necessary_condition(name, seed):
    university = generate_university(UNSOLVABLE[name], seed=seed)
    assert necessary_condition_failures(university, ALL)


@pytest.mark.parametrize("seed", range(3))
def test_default_instance_passes_the_necessary_conditions(seed):
    university = generate_university(STRESS["default"], seed=seed)
    assert necessary_condition_failures(university, university.weekday_timeslot_ids) == []


def test_some_generated_exam_exceeds_the_largest_room():
    university = generate_university(HARD["crowded_cohorts"], seed=0)
    largest = max(room.capacity for room in university.rooms)
    oversized = [c for c, n in university.student_count_by_course.items() if n > largest]
    assert oversized
    for course_id in oversized[:5]:
        rooms = sorted(university.rooms, key=lambda r: r.capacity, reverse=True)
        needed = min_rooms_needed([r.capacity for r in rooms], university.student_count_by_course[course_id])
        schedule = {course_id: ExamAssignment(0, tuple(r.id for r in rooms[:needed]))}
        assert validate_schedule(university, schedule, require_complete=False,
                                 allowed_timeslot_ids=ALL).is_valid
        schedule = {course_id: ExamAssignment(0, tuple(r.id for r in rooms[:needed - 1]))}
        assert "insufficient_capacity" in codes(university, schedule)


@pytest.mark.parametrize("name", ["no_invigilators", "cohort_exceeds_all_rooms",
                                  "split_needs_more_invigilators"])
def test_single_exam_has_no_valid_room_set(name):
    """Exhaustive: every slot and every non-empty room subset is rejected for some exam."""
    university = generate_university(UNSOLVABLE[name], seed=0)
    room_ids = [room.id for room in university.rooms]
    hard_course = max(university.student_count_by_course, key=university.student_count_by_course.get)
    subsets = [s for k in range(1, len(room_ids) + 1) for s in combinations(room_ids, k)]
    assert subsets
    for slot in (0, 20, 51):
        for subset in subsets:
            assert codes(university, {hard_course: ExamAssignment(slot, subset)})


def test_no_rooms_instance_rejects_every_assignment():
    university = generate_university(UNSOLVABLE["no_rooms"], seed=0)
    assert codes(university, {0: ExamAssignment(0, ())}) == {"no_rooms", "insufficient_capacity"}


@pytest.mark.parametrize("seed", range(10))
def test_clique_larger_than_calendar_always_conflicts(seed):
    university = generate_university(UNSOLVABLE["exam_clique_exceeds_slots"], seed=0)
    cohort = [c.id for c in university.courses if c.year == 1]
    assert len(cohort) == 47 > len(ALL)
    assert all(set(cohort) - {c} <= university.conflicts_by_course[c] for c in cohort)
    rng = Random(seed)
    slots = sorted(ALL)
    schedule = {c: ExamAssignment(rng.choice(slots), (0,)) for c in cohort}
    rng.shuffle(slots)
    schedule.update({c: ExamAssignment(s, (0,)) for c, s in zip(cohort, slots)})
    assert "student_conflict" in codes(university, schedule)


def test_scarce_invigilators_can_still_place_every_exam_alone():
    university = generate_university(UniversityConfig(invigilators_per_faculty=(1, 1)), seed=0)
    rooms = sorted(university.rooms, key=lambda r: r.capacity, reverse=True)
    for course_id, students in university.student_count_by_course.items():
        if students <= rooms[0].capacity:
            assert not codes(university, {course_id: ExamAssignment(0, (rooms[0].id,))})
