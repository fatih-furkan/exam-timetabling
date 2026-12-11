"""Room combinations for one exam in one timeslot.

The allocator only proposes candidates from the rooms that are still free in a
timeslot and the invigilators the exam's faculty has left there. Every schedule
built from these candidates is still checked with ``core.validate_schedule``.
"""

from bisect import bisect_left
from collections import Counter
from itertools import accumulate, combinations_with_replacement
from math import comb
from typing import Collection, Iterable, Mapping

from core import ExamAssignment, University

# Upper bound on visited search nodes per combination size. The default room
# pool never comes close; it only keeps very large room pools tractable.
SEARCH_NODE_LIMIT = 20_000


def slot_resources(
    university: University,
    schedule: Mapping[int, ExamAssignment],
    slot_course_ids: Iterable[int],
    faculty_id: int,
) -> tuple[list[int], int]:
    """Return the free room IDs and the faculty's remaining invigilators in a slot.

    ``slot_course_ids`` lists the scheduled courses that keep their place in the
    slot; leave out the course that is being (re)allocated.
    """
    used_rooms: set[int] = set()
    faculty_rooms = 0
    for course_id in slot_course_ids:
        room_ids = schedule[course_id].room_ids
        used_rooms.update(room_ids)
        if university.faculty_by_course[course_id] == faculty_id:
            faculty_rooms += len(room_ids)
    free_room_ids = [room.id for room in university.rooms if room.id not in used_rooms]
    remaining = university.faculties_by_id[faculty_id].invigilator_count - faculty_rooms
    return free_room_ids, max(0, remaining)


def room_options(
    university: University,
    course_id: int,
    free_room_ids: Collection[int],
    max_rooms: int,
    *,
    per_size: int = 4,
    smallest_only: bool = False,
) -> list[tuple[int, ...]]:
    """List room combinations that seat every enrolled student.

    Options are ordered by room count, then by empty seats. At most ``per_size``
    options are kept for every room count, so split alternatives stay available.
    A combination never contains a room it does not need: removing any room
    would leave students without a seat.

    When the caller only uses the best option, stop at the first feasible size.
    """
    need = university.student_count_by_course[course_id]
    rooms = sorted(
        (university.rooms_by_id[room_id] for room_id in free_room_ids),
        key=lambda room: (-room.capacity, room.id),
    )
    capacities = [room.capacity for room in rooms]
    prefix = [0, *accumulate(capacities)]
    limit = min(max_rooms, len(rooms))
    if limit < 1 or prefix[limit] < need:
        return []
    minimum_size = bisect_left(prefix, need, 1, limit + 1)

    if smallest_only and per_size == 1:
        ids_by_capacity: dict[int, list[int]] = {}
        for room in rooms:
            ids_by_capacity.setdefault(room.capacity, []).append(room.id)
        distinct = len(ids_by_capacity)
        if distinct < len(rooms) and comb(distinct + minimum_size - 1, minimum_size) <= SEARCH_NODE_LIMIT:
            return _best_with_capacity_groups(ids_by_capacity, need, minimum_size)

    options: list[tuple[int, ...]] = []
    for size in range(minimum_size, limit + 1):
        # Even the smallest size - 1 rooms already suffice, so every cover at
        # this size or larger would contain a redundant room.
        if size > 1 and prefix[-1] - prefix[-size] >= need:
            break
        covers = _minimal_covers(capacities, prefix, need, size)
        covers.sort(key=lambda indices: (
            sum(capacities[index] for index in indices) - need,
            [rooms[index].id for index in indices],
        ))
        options.extend(
            tuple(sorted(rooms[index].id for index in indices)) for indices in covers[:per_size]
        )
        if smallest_only and options:
            break
    return options


def _best_with_capacity_groups(
    ids_by_capacity: dict[int, list[int]], need: int, size: int,
) -> list[tuple[int, ...]]:
    """Check each capacity pattern once, then choose IDs with the usual tie-break."""
    best: tuple[int, tuple[int, ...]] | None = None
    for pattern in combinations_with_replacement(ids_by_capacity, size):
        total = sum(pattern)
        if total < need or (best is not None and total > best[0]):
            continue
        counts = Counter(pattern)
        if any(count > len(ids_by_capacity[capacity]) for capacity, count in counts.items()):
            continue
        ids = tuple(room_id for capacity, count in counts.items() for room_id in ids_by_capacity[capacity][:count])
        candidate = (total, ids)
        if best is None or candidate < best:
            best = candidate
    return [tuple(sorted(best[1]))] if best is not None else []


def min_room_count(university: University, course_id: int) -> int | None:
    """Fewest rooms that could seat the exam in an empty slot, or None if none can."""
    need = university.student_count_by_course[course_id]
    total = 0
    for count, capacity in enumerate(sorted((room.capacity for room in university.rooms), reverse=True), 1):
        total += capacity
        if total >= need:
            return count
    return None


def unplaceable_courses(university: University) -> list[int]:
    """Courses that fit no room combination even in an otherwise empty slot."""
    blocked = []
    for course in university.courses:
        count = min_room_count(university, course.id)
        invigilators = university.faculties_by_id[university.faculty_by_course[course.id]].invigilator_count
        if count is None or count > invigilators:
            blocked.append(course.id)
    return blocked


def _minimal_covers(
    capacities: list[int], prefix: list[int], need: int, size: int
) -> list[tuple[int, ...]]:
    """Index tuples of exactly ``size`` rooms whose capacity is just enough.

    ``capacities`` is sorted in descending order, so the last chosen room is the
    smallest one. A cover is minimal when the rooms before it are not enough.
    """
    covers: list[tuple[int, ...]] = []
    budget = SEARCH_NODE_LIMIT
    chosen: list[int] = []

    def visit(start: int, total: int) -> None:
        nonlocal budget
        remaining = size - len(chosen)
        if remaining == 0:
            if total >= need:
                covers.append(tuple(chosen))
            return
        if total >= need:
            return
        for index in range(start, len(capacities) - remaining + 1):
            if budget <= 0:
                return
            budget -= 1
            # Later indices only offer smaller rooms.
            if total + prefix[index + remaining] - prefix[index] < need:
                return
            chosen.append(index)
            visit(index + 1, total + capacities[index])
            chosen.pop()

    visit(0, 0)
    return covers
