"""Move, Swap and Reallocate neighbourhood operations shared by local search.

Each operation returns a new candidate schedule and leaves its input untouched.
``random_neighbor`` validates candidates with the core rules and rejects any
candidate with a hard constraint violation.
"""

from dataclasses import dataclass
from random import Random
from typing import Collection, Mapping, Sequence

from core import ExamAssignment, Schedule, University

from .common import courses_by_slot, is_valid_change
from .room_allocator import room_options, slot_resources

MOVE = "move"
SWAP = "swap"
REALLOCATE = "reallocate"
OPERATIONS = (MOVE, SWAP, REALLOCATE)
OPERATION_WEIGHTS = (0.5, 0.3, 0.2)


@dataclass(frozen=True)
class Neighbor:
    operation: str
    schedule: Schedule
    changed: tuple[int, ...]


def move(
    university: University,
    schedule: Mapping[int, ExamAssignment],
    course_id: int,
    timeslot_id: int,
    by_slot: Mapping[int, Collection[int]] | None = None,
) -> Schedule | None:
    """Move an exam to another slot with the best free room combination there."""
    if schedule[course_id].timeslot_id == timeslot_id:
        return None
    by_slot = courses_by_slot(schedule) if by_slot is None else by_slot
    rooms = _best_rooms(university, schedule, course_id, by_slot.get(timeslot_id, ()))
    if rooms is None:
        return None
    candidate = dict(schedule)
    candidate[course_id] = ExamAssignment(timeslot_id, rooms)
    return candidate


def swap(
    university: University,
    schedule: Mapping[int, ExamAssignment],
    first_id: int,
    second_id: int,
    by_slot: Mapping[int, Collection[int]] | None = None,
) -> Schedule | None:
    """Exchange the slots of two exams and choose rooms for both again."""
    first_slot = schedule[first_id].timeslot_id
    second_slot = schedule[second_id].timeslot_id
    if first_slot == second_slot:
        return None
    by_slot = courses_by_slot(schedule) if by_slot is None else by_slot
    first_rooms = _best_rooms(
        university, schedule, first_id, set(by_slot.get(second_slot, ())) - {second_id}
    )
    second_rooms = _best_rooms(
        university, schedule, second_id, set(by_slot.get(first_slot, ())) - {first_id}
    )
    if first_rooms is None or second_rooms is None:
        return None
    candidate = dict(schedule)
    candidate[first_id] = ExamAssignment(second_slot, first_rooms)
    candidate[second_id] = ExamAssignment(first_slot, second_rooms)
    return candidate


def reallocate(
    university: University,
    schedule: Mapping[int, ExamAssignment],
    course_id: int,
    rng: Random,
    by_slot: Mapping[int, Collection[int]] | None = None,
    *,
    per_size: int = 3,
) -> Schedule | None:
    """Give an exam a different room combination in its slot, split or merged."""
    current = schedule[course_id]
    by_slot = courses_by_slot(schedule) if by_slot is None else by_slot
    others = set(by_slot.get(current.timeslot_id, ())) - {course_id}
    free_rooms, invigilators = slot_resources(
        university, schedule, others, university.faculty_by_course[course_id]
    )
    options = [
        rooms for rooms in room_options(university, course_id, free_rooms, invigilators, per_size=per_size)
        if rooms != tuple(sorted(current.room_ids))
    ]
    if not options:
        return None
    candidate = dict(schedule)
    candidate[course_id] = ExamAssignment(current.timeslot_id, rng.choice(options))
    return candidate


def random_neighbor(
    university: University,
    schedule: Mapping[int, ExamAssignment],
    allowed_timeslot_ids: Sequence[int],
    rng: Random,
) -> Neighbor | None:
    """Draw one random operation. Returns None when it yields no valid candidate."""
    course_ids = list(schedule)
    if not course_ids:
        return None
    operation = rng.choices(OPERATIONS, OPERATION_WEIGHTS)[0]
    by_slot = courses_by_slot(schedule)
    course_id = rng.choice(course_ids)
    if operation == MOVE:
        changed: tuple[int, ...] = (course_id,)
        candidate = move(university, schedule, course_id, rng.choice(allowed_timeslot_ids), by_slot)
    elif operation == SWAP:
        other_id = rng.choice(course_ids)
        changed = (course_id, other_id)
        candidate = swap(university, schedule, course_id, other_id, by_slot)
    else:
        changed = (course_id,)
        candidate = reallocate(university, schedule, course_id, rng, by_slot)
    if candidate is None or not is_valid_change(university, candidate, changed, allowed_timeslot_ids):
        return None
    return Neighbor(operation, candidate, changed)


def _best_rooms(
    university: University,
    schedule: Mapping[int, ExamAssignment],
    course_id: int,
    slot_course_ids: Collection[int],
) -> tuple[int, ...] | None:
    free_rooms, invigilators = slot_resources(
        university, schedule, slot_course_ids, university.faculty_by_course[course_id]
    )
    options = room_options(
        university, course_id, free_rooms, invigilators, per_size=1, smallest_only=True,
    )
    return options[0] if options else None
