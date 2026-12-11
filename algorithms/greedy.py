"""One constructive Greedy pass: place the hardest exams first, cheapest slot first."""

from dataclasses import dataclass
from random import Random
from typing import Collection

from core import ExamAssignment, OptimizationStep, PenaltyWeights, Schedule, University

from .common import courses_by_slot, is_valid_change, scoped_penalty
from .room_allocator import min_room_count, room_options, slot_resources


@dataclass(frozen=True)
class GreedyAttempt:
    schedule: Schedule | None
    penalty: float
    evaluated_solutions: int
    history: tuple[OptimizationStep, ...]
    failed_course_id: int | None = None


def exam_order(university: University, rng: Random | None = None) -> list[int]:
    """Hardest exams first: more rooms needed, more conflicts, more students.

    With ``rng`` every exam's rank is perturbed by up to a tenth of the exam
    count, which gives restarts a different but still sensible order.
    """
    unplaceable = len(university.rooms) + 1

    def difficulty(course_id: int) -> tuple[int, int, int, int]:
        rooms = min_room_count(university, course_id)
        return (
            -(unplaceable if rooms is None else rooms),
            -len(university.conflicts_by_course[course_id]),
            -university.student_count_by_course[course_id],
            course_id,
        )

    order = sorted(university.courses_by_id, key=difficulty)
    if rng is None:
        return order
    window = max(3.0, len(order) / 10)
    noisy_rank = {course_id: rank + rng.uniform(0, window) for rank, course_id in enumerate(order)}
    return sorted(order, key=noisy_rank.__getitem__)


def construct_schedule(
    university: University,
    allowed_timeslot_ids: Collection[int],
    weights: PenaltyWeights,
    rng: Random | None = None,
    *,
    snapshot_interval: int = 0,
) -> GreedyAttempt:
    """Place every exam once. ``rng=None`` gives the deterministic first attempt.

    For each exam every allowed slot without a conflicting exam is tried with
    its best room combination (fewest rooms, fewest empty seats). The slot that
    raises the partial-schedule penalty least wins; ties go to fewer rooms and
    fewer empty seats, then to the earlier slot or, with ``rng``, a random one.
    """
    slots = sorted(allowed_timeslot_ids)
    schedule: Schedule = {}
    by_slot = courses_by_slot(schedule)
    penalty = 0.0
    evaluated = 0
    history = [OptimizationStep(0, 0.0, 0.0, {} if snapshot_interval else None)]

    for placed, course_id in enumerate(exam_order(university, rng), 1):
        conflicts = university.conflicts_by_course[course_id]
        faculty_id = university.faculty_by_course[course_id]
        need = university.student_count_by_course[course_id]
        scope = [other for other in conflicts if other in schedule]
        base = scoped_penalty(university, schedule, scope, weights)

        candidates = []
        for position, slot_id in enumerate(slots):
            if conflicts & by_slot[slot_id]:
                continue
            free_rooms, invigilators = slot_resources(
                university, schedule, by_slot[slot_id], faculty_id
            )
            options = room_options(
                university, course_id, free_rooms, invigilators, per_size=1, smallest_only=True,
            )
            if not options:
                continue
            assignment = ExamAssignment(slot_id, options[0])
            trial = {other: schedule[other] for other in scope}
            trial[course_id] = assignment
            delta = scoped_penalty(university, trial, trial, weights) - base
            evaluated += 1
            empty_seats = sum(university.rooms_by_id[room].capacity for room in options[0]) - need
            tie = rng.random() if rng is not None else position
            candidates.append((delta, len(options[0]), empty_seats, tie, assignment))

        candidates.sort(key=lambda candidate: candidate[:4])
        for delta, _, _, _, assignment in candidates:
            schedule[course_id] = assignment
            if is_valid_change(university, schedule, (course_id,), allowed_timeslot_ids):
                break
            del schedule[course_id]
        if course_id not in schedule:
            return GreedyAttempt(None, penalty, evaluated, tuple(history), course_id)

        by_slot[assignment.timeslot_id].add(course_id)
        penalty += delta
        snapshot = schedule if snapshot_interval and placed % snapshot_interval == 0 else None
        history.append(OptimizationStep(placed, penalty, penalty, snapshot))

    return GreedyAttempt(schedule, penalty, evaluated, tuple(history))
