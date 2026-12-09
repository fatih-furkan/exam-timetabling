"""Independent objective tests: hand-computed cases, then a per-student oracle on growing instances."""

from random import Random

import pytest

from core import (
    Course, Department, ExamAssignment, Faculty, PenaltyWeights, Room, Student, University,
    evaluate_schedule, generate_university, make_example,
)
from instances import STRESS
from reference import LEGAL_SLOTS, WEEKDAY_SLOTS, as_tuple, random_schedule, reference_penalty


def single_student(credits):
    return University(
        (Faculty(0, "F", 9),), (Department(0, "D", 0),),
        tuple(Course(i, f"C{i}", 0, 1, c) for i, c in enumerate(credits)),
        (Student(0, 0, 1, tuple(range(len(credits)))),),
        tuple(Room(i, f"R{i}", 1) for i in range(5)),
    )


def assert_matches_reference(university, schedule, weights):
    raw, weighted, total = reference_penalty(university, schedule, weights)
    result = evaluate_schedule(university, schedule, weights)
    assert as_tuple(result.raw) == raw
    assert as_tuple(result.weighted) == pytest.approx(weighted)
    assert result.total == pytest.approx(total)
    return result


# --------------------------------------------------------------------------- level 1: by hand


def test_example_schedule_hand_computed():
    university, schedule = make_example()
    result = assert_matches_reference(university, schedule, PenaltyWeights())
    # Only the split exam (two rooms) is penalised; all gaps are long enough.
    assert as_tuple(result.raw) == (0, 0, 0, 1, 0)
    assert result.total == 1


# credits, (slot ids), expected raw
HAND_CASES = [
    # Two exams same day, then a third the next morning.
    ((2, 6, 4), (0, 1, 4), (1, 2, 5, 0, 0)),
    # Four exams on one day: 6 pairs, credits 2*4=8 -> excess 2, prep 1+1+1.
    ((2, 2, 2, 2), (0, 1, 2, 3), (6, 2, 3, 0, 0)),
    # Exactly the daily credit limit: no excess.
    ((2, 4), (0, 2), (1, 0, 2, 0, 0)),
    # Gap exactly meets the requirement for 6 credits (3 empty days).
    ((2, 6), (0, 16), (0, 0, 0, 0, 0)),
    # Gap one day short for 6 credits, across the first weekend: Fri(4) -> Mon(7).
    ((3, 6), (16, 28), (0, 0, 1, 0, 0)),
    # Saturday exam followed by Monday exam: one empty day (Sunday).
    ((2, 4), (20, 28), (0, 0, 1, 0, 1)),
    # Both Saturdays.
    ((2, 2), (20, 48), (0, 0, 0, 0, 2)),
    # Order in the dict does not matter; chronological order does.
    ((6, 2), (4, 0), (0, 0, 3, 0, 0)),
    # Last slot of week one to first slot of week two.
    ((5, 5), (23, 28), (0, 0, 1, 0, 1)),
]


@pytest.mark.parametrize(("credits", "slots", "expected"), HAND_CASES)
def test_hand_computed_single_student(credits, slots, expected):
    assert all(slot in LEGAL_SLOTS for slot in slots)
    university = single_student(credits)
    schedule = {i: ExamAssignment(slot, (0,)) for i, slot in enumerate(slots)}
    result = assert_matches_reference(university, schedule, PenaltyWeights())
    assert as_tuple(result.raw) == expected


@pytest.mark.parametrize(("room_count", "split"), [(1, 0), (2, 1), (3, 4), (4, 9), (5, 16)])
def test_room_split_is_quadratic_per_exam_and_additive(room_count, split):
    university = single_student((2, 2))
    schedule = {0: ExamAssignment(0, tuple(range(room_count))), 1: ExamAssignment(40, (0, 1))}
    result = assert_matches_reference(university, schedule, PenaltyWeights())
    assert result.raw.squared_room_split == split + 1


# --------------------------------------------------------------------------- level 2: random weights


def random_weights(rng):
    return PenaltyWeights(
        same_day_pairs=rng.uniform(0, 20), excess_daily_credits=rng.uniform(0, 5),
        missing_preparation_days=rng.uniform(0, 5), squared_room_split=rng.uniform(0, 3),
        saturday_exams=rng.choice((0, 1, 100, 1000)), daily_credit_limit=rng.randint(0, 12),
        preparation_days_by_credit=tuple(rng.randint(0, 5) for _ in range(5)),
    )


@pytest.mark.parametrize("seed", range(30))
def test_tiny_instances_with_random_weights(seed):
    rng = Random(seed)
    university = generate_university(STRESS["tiny"], seed=seed)
    schedule = random_schedule(university, rng, coverage=rng.choice((0.3, 1.0)))
    assert_matches_reference(university, schedule, random_weights(rng))


# --------------------------------------------------------------------------- level 3: growing instances


@pytest.mark.parametrize("seed", range(10))
@pytest.mark.parametrize("name", ["small", "default", "heavy_carryover"])
def test_generated_instances_match_reference(name, seed):
    rng = Random(1000 + seed)
    university = generate_university(STRESS[name], seed=seed)
    # Few slots crowd exams together and stress same-day and preparation terms.
    pool = rng.sample(sorted(LEGAL_SLOTS), rng.choice((3, 10, 46)))
    schedule = random_schedule(university, rng, coverage=rng.choice((0.5, 1.0)), slot_pool=pool)
    assert_matches_reference(university, schedule, PenaltyWeights())
    assert_matches_reference(university, schedule, random_weights(rng))


@pytest.mark.parametrize("seed", range(2))
@pytest.mark.parametrize("name", ["crowded_cohorts", "large"])
def test_large_instances_match_reference(name, seed):
    rng = Random(seed)
    university = generate_university(STRESS[name], seed=seed)
    schedule = random_schedule(university, rng, slot_pool=WEEKDAY_SLOTS, max_rooms=5)
    assert_matches_reference(university, schedule, PenaltyWeights())


def test_worst_case_everything_in_one_slot():
    university = generate_university(STRESS["default"], seed=7)
    schedule = {course.id: ExamAssignment(20, (0,)) for course in university.courses}
    result = assert_matches_reference(university, schedule, PenaltyWeights())
    assert result.raw.saturday_exams == len(university.courses)
    assert result.raw.same_day_pairs > 0
