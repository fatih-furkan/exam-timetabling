"""Shared helpers that apply the core rules to the part of a schedule that changed.

Both helpers call ``core.validate_schedule`` and ``core.evaluate_schedule``; they
only choose which assignments to pass in.

* Hard constraints only relate exams that share a timeslot. When the rest of the
  schedule is valid, validating the exams in the changed exams' timeslots
  decides whether the whole candidate is valid.
* Every soft penalty either belongs to a single exam or to a group of students,
  and every exam of such a group shares students with each changed exam in it.
  Scoring the changed exams together with their conflicting exams therefore
  gives the exact change of the total penalty.
"""

from collections import defaultdict
from typing import Collection, Iterable, Mapping

from core import ExamAssignment, PenaltyWeights, University, evaluate_schedule, validate_schedule


def courses_by_slot(schedule: Mapping[int, ExamAssignment]) -> dict[int, set[int]]:
    by_slot: dict[int, set[int]] = defaultdict(set)
    for course_id, assignment in schedule.items():
        by_slot[assignment.timeslot_id].add(course_id)
    return by_slot


def is_valid_change(
    university: University,
    candidate: Mapping[int, ExamAssignment],
    changed: Iterable[int],
    allowed_timeslot_ids: Collection[int],
) -> bool:
    """Validate a candidate that differs from a valid schedule only in ``changed``."""
    slots = {candidate[course_id].timeslot_id for course_id in changed}
    affected = {
        course_id: assignment for course_id, assignment in candidate.items()
        if assignment.timeslot_id in slots
    }
    return validate_schedule(
        university, affected, require_complete=False, allowed_timeslot_ids=allowed_timeslot_ids
    ).is_valid


def penalty_scope(university: University, changed: Iterable[int]) -> set[int]:
    """The changed courses and every course that shares a student with one of them."""
    scope: set[int] = set()
    for course_id in changed:
        scope.add(course_id)
        scope |= university.conflicts_by_course[course_id]
    return scope


def scoped_penalty(
    university: University,
    schedule: Mapping[int, ExamAssignment],
    scope: Iterable[int],
    weights: PenaltyWeights,
) -> float:
    subset = {course_id: schedule[course_id] for course_id in scope if course_id in schedule}
    return evaluate_schedule(university, subset, weights).total


def penalty_delta(
    university: University,
    before: Mapping[int, ExamAssignment],
    after: Mapping[int, ExamAssignment],
    changed: Iterable[int],
    weights: PenaltyWeights,
) -> float:
    """Exact ``total(after) - total(before)`` when only ``changed`` assignments differ."""
    scope = penalty_scope(university, changed)
    return (
        scoped_penalty(university, after, scope, weights)
        - scoped_penalty(university, before, scope, weights)
    )


def uses_saturday(university: University, schedule: Mapping[int, ExamAssignment]) -> bool:
    return any(
        university.timeslots_by_id[assignment.timeslot_id].is_saturday
        for assignment in schedule.values()
    )
