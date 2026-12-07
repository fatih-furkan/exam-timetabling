"""Tests for raw and weighted objective components."""

from dataclasses import replace

import pytest

from core import (
    Course, Department, ExamAssignment, Faculty, PenaltyComponents, PenaltyWeights, Room, Student,
    University, evaluate_schedule, make_example,
)


def cohort(credits):
    course_ids = tuple(range(len(credits)))
    return University(
        (Faculty(0, "F", 5),),
        (Department(0, "D", 0),),
        tuple(Course(i, str(i), 0, 1, credit) for i, credit in enumerate(credits)),
        (Student(0, 0, 1, course_ids),),
        tuple(Room(i, str(i), 1) for i in range(5)),
    )


@pytest.mark.parametrize(("credits", "pairs", "excess", "weighted_load"), [
    ((2, 2), 1, 0, 10),
    ((4, 4), 1, 2, 14),
    ((6, 6), 1, 6, 22),
    ((4, 4, 4), 3, 6, 42),
])
def test_same_day_load_examples(credits, pairs, excess, weighted_load):
    university = cohort(credits)
    schedule = {i: ExamAssignment(i, (0,)) for i in range(len(credits))}
    result = evaluate_schedule(university, schedule, PenaltyWeights())
    assert result.raw.same_day_pairs == pairs
    assert result.raw.excess_daily_credits == excess
    assert result.weighted.same_day_pairs + result.weighted.excess_daily_credits == weighted_load


@pytest.mark.parametrize(("credit", "next_slot", "missing"), [
    (2, 4, 1), (3, 4, 1), (4, 4, 2), (5, 4, 2), (6, 4, 3), (6, 8, 2), (6, 16, 0),
])
def test_preparation_uses_credit_of_next_exam(credit, next_slot, missing):
    university = cohort((2, credit))
    schedule = {1: ExamAssignment(next_slot, (0,)), 0: ExamAssignment(0, (0,))}
    result = evaluate_schedule(university, schedule, PenaltyWeights())
    assert result.raw.missing_preparation_days == missing
    assert result.weighted.missing_preparation_days == missing * 3


def test_same_day_preparation_uses_exam_time_to_break_ties():
    university = cohort((2, 6))
    schedule = {1: ExamAssignment(0, (0,)), 0: ExamAssignment(3, (0,))}
    result = evaluate_schedule(university, schedule, PenaltyWeights())
    assert result.raw.missing_preparation_days == 1


def test_weekend_days_count_toward_preparation():
    university = cohort((2, 6))
    friday = next(slot for slot in university.timeslots if slot.day == 4)
    monday = next(slot for slot in university.timeslots if slot.day == 7)
    schedule = {0: ExamAssignment(friday.id, (0,)), 1: ExamAssignment(monday.id, (0,))}
    assert evaluate_schedule(university, schedule, PenaltyWeights()).raw.missing_preparation_days == 1


def test_identical_enrollments_contribute_once_per_student():
    university = cohort((2, 6, 4))
    university = replace(
        university,
        students=(*university.students, Student(1, 0, 1, (2, 0, 1))),
    )
    schedule = {0: ExamAssignment(0, (0, 1)), 1: ExamAssignment(1, (0, 1))}
    result = evaluate_schedule(university, schedule, PenaltyWeights())
    assert result.raw == PenaltyComponents(2, 4, 6, 2, 0)


def test_empty_and_single_exam_partial_schedules():
    university = cohort((6, 6))
    assert evaluate_schedule(university, {}, PenaltyWeights()).total == 0
    result = evaluate_schedule(university, {1: ExamAssignment(0, (0,))}, PenaltyWeights())
    assert result.raw == PenaltyComponents(0, 0, 0, 0, 0)


@pytest.mark.parametrize("room_count", [1, 2, 3, 4, 5])
def test_saturday_and_quadratic_room_split(room_count):
    university = cohort((2,))
    result = evaluate_schedule(
        university, {0: ExamAssignment(20, tuple(range(room_count)))}, PenaltyWeights(),
    )
    assert result.raw == PenaltyComponents(0, 0, 0, (room_count - 1) ** 2, 1)
    assert result.total == 100 + (room_count - 1) ** 2


def test_weights_thresholds_and_sums_across_students():
    university, _ = make_example()
    schedule = {0: ExamAssignment(20, (0, 1)), 1: ExamAssignment(21, (0,)),
                2: ExamAssignment(22, (0,))}
    weights = PenaltyWeights(
        same_day_pairs=1.5, excess_daily_credits=4, missing_preparation_days=5,
        squared_room_split=6, saturday_exams=7, daily_credit_limit=4,
        preparation_days_by_credit=(0, 0, 3, 3, 4),
    )
    result = evaluate_schedule(university, schedule, weights)
    assert result.raw == PenaltyComponents(2, 10, 7, 1, 3)
    assert result.weighted == PenaltyComponents(3, 40, 35, 6, 21)
    assert result.total == 105
