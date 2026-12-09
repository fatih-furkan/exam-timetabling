"""Naive reference implementations written directly from the specification.

These helpers loop over individual students, exams and rooms and use none of the
core's derived indexes, enrollment groups or timeslot objects. A disagreement with
the core therefore points at a rule or optimisation bug in one of the two.
"""

from collections import Counter, defaultdict
from itertools import combinations
from random import Random

HOURS = ((9, 11), (11, 13), (14, 16), (16, 18))
FRIDAY, SATURDAY, SUNDAY = 4, 5, 6


def legal_slots() -> dict[int, tuple[int, int, int]]:
    """Slot id -> (day, start_hour, end_hour) for the two-week exam period."""
    slots = {}
    for day in range(14):
        weekday = day % 7
        if weekday == SUNDAY:
            continue
        for index, (start, end) in enumerate(HOURS):
            if weekday == FRIDAY and start == 11:
                continue
            slots[day * 4 + index] = (day, start, end)
    return slots


LEGAL_SLOTS = legal_slots()
WEEKDAY_SLOTS = frozenset(s for s, (day, _, _) in LEGAL_SLOTS.items() if day % 7 != SATURDAY)
SATURDAY_SLOTS = frozenset(LEGAL_SLOTS) - WEEKDAY_SLOTS


def enrollment(university, course_id: int) -> int:
    return sum(course_id in student.course_ids for student in university.students)


# --------------------------------------------------------------------------- objective


def reference_penalty(university, schedule, weights):
    """Return (raw, weighted, total) as plain tuples, computed per student."""
    credits = {course.id: course.credits for course in university.courses}
    pairs = excess = missing = 0
    for student in university.students:
        exams = sorted(
            (LEGAL_SLOTS[schedule[c].timeslot_id][0], LEGAL_SLOTS[schedule[c].timeslot_id][1], c)
            for c in student.course_ids if c in schedule
        )
        per_day: dict[int, list[int]] = defaultdict(list)
        for day, _, course_id in exams:
            per_day[day].append(credits[course_id])
        for day_credits in per_day.values():
            n = len(day_credits)
            pairs += n * (n - 1) // 2
            excess += max(0, sum(day_credits) - weights.daily_credit_limit)
        for (previous_day, _, _), (next_day, _, next_course) in zip(exams, exams[1:]):
            required = weights.preparation_days_by_credit[credits[next_course] - 2]
            actual = max(0, next_day - previous_day - 1)
            missing += max(0, required - actual)
    split = sum((len(a.room_ids) - 1) ** 2 for a in schedule.values())
    saturday = sum(LEGAL_SLOTS[a.timeslot_id][0] % 7 == SATURDAY for a in schedule.values())
    raw = (pairs, excess, missing, split, saturday)
    factors = (
        weights.same_day_pairs, weights.excess_daily_credits, weights.missing_preparation_days,
        weights.squared_room_split, weights.saturday_exams,
    )
    weighted = tuple(value * factor for value, factor in zip(raw, factors))
    return raw, weighted, sum(weighted)


def as_tuple(components) -> tuple:
    return (
        components.same_day_pairs, components.excess_daily_credits,
        components.missing_preparation_days, components.squared_room_split,
        components.saturday_exams,
    )


# --------------------------------------------------------------------------- validator


def violation_key(violation) -> tuple:
    """Normalise a core violation so that reporting order does not matter."""
    code = violation.code
    if code in ("unknown_course", "missing_course", "no_rooms", "insufficient_capacity"):
        return code, violation.course_ids[0]
    if code == "disallowed_timeslot":
        return code, violation.course_ids[0], violation.timeslot_id
    if code in ("duplicate_room", "unknown_room"):
        return code, violation.course_ids[0], violation.room_id
    if code == "student_conflict":
        return code, frozenset(violation.course_ids), violation.timeslot_id
    if code == "room_conflict":
        return code, violation.timeslot_id, violation.room_id
    if code == "invigilator_limit":
        return code, violation.timeslot_id, violation.faculty_id
    raise AssertionError(f"undocumented violation code {code}")


def core_violations(result) -> Counter:
    return Counter(violation_key(v) for v in result.violations)


def reference_violations(university, schedule, *, require_complete, allowed) -> Counter:
    courses = {course.id: course for course in university.courses}
    departments = {d.id: d for d in university.departments}
    invigilators = {f.id: f.invigilator_count for f in university.faculties}
    capacities = {room.id: room.capacity for room in university.rooms}
    found: Counter = Counter()
    by_slot: dict[int, list[int]] = defaultdict(list)
    room_users: dict[tuple[int, int], int] = Counter()
    faculty_rooms: dict[tuple[int, int], int] = Counter()

    for course_id, assignment in schedule.items():
        if course_id not in courses:
            found["unknown_course", course_id] += 1
            continue
        slot = assignment.timeslot_id
        legal = slot in LEGAL_SLOTS
        if not legal or slot not in allowed:
            found["disallowed_timeslot", course_id, slot] += 1
        if not assignment.room_ids:
            found["no_rooms", course_id] += 1
        unique = []
        for position, room in enumerate(assignment.room_ids):
            if room in assignment.room_ids[:position]:
                found["duplicate_room", course_id, room] += 1
            elif room not in capacities:
                found["unknown_room", course_id, room] += 1
            else:
                unique.append(room)
        if sum(capacities[r] for r in unique) < enrollment(university, course_id):
            found["insufficient_capacity", course_id] += 1
        if legal:
            by_slot[slot].append(course_id)
            faculty = departments[courses[course_id].department_id].faculty_id
            faculty_rooms[slot, faculty] += len(unique)
            for room in unique:
                room_users[slot, room] += 1

    for slot, slot_courses in by_slot.items():
        for left, right in combinations(slot_courses, 2):
            if any(left in s.course_ids and right in s.course_ids for s in university.students):
                found["student_conflict", frozenset((left, right)), slot] += 1
    for (slot, room), users in room_users.items():
        if users > 1:
            found["room_conflict", slot, room] += users - 1
    for (slot, faculty), used in faculty_rooms.items():
        if used > invigilators[faculty]:
            found["invigilator_limit", slot, faculty] += 1
    if require_complete:
        for course_id in courses:
            if course_id not in schedule:
                found["missing_course", course_id] += 1
    return found


# --------------------------------------------------------------------------- feasibility


def min_rooms_needed(capacities, students: int) -> int | None:
    """Smallest number of rooms (at least one) that can seat the exam, or None."""
    total = 0
    for count, capacity in enumerate(sorted(capacities, reverse=True), start=1):
        total += capacity
        if total >= students:
            return count
    return None


def necessary_condition_failures(university, slot_ids) -> list[str]:
    """Simple necessary feasibility checks. An empty list is not a solvability proof."""
    failures = []
    capacities = [room.capacity for room in university.rooms]
    departments = {d.id: d for d in university.departments}
    invigilators = {f.id: f.invigilator_count for f in university.faculties}
    rooms_by_faculty: Counter = Counter()
    for course in university.courses:
        needed = min_rooms_needed(capacities, enrollment(university, course.id))
        faculty = departments[course.department_id].faculty_id
        if needed is None:
            failures.append(f"course {course.id} exceeds total room capacity")
            continue
        if needed > invigilators[faculty]:
            failures.append(f"course {course.id} needs more rooms than faculty invigilators")
        rooms_by_faculty[faculty] += needed
    for faculty, needed in rooms_by_faculty.items():
        if needed > invigilators[faculty] * len(slot_ids):
            failures.append(f"faculty {faculty} invigilator-slots are insufficient")
    if sum(rooms_by_faculty.values()) > len(capacities) * len(slot_ids):
        failures.append("room-slots are insufficient")
    seats = Counter()
    for course in university.courses:
        seats[departments[course.department_id].faculty_id] += enrollment(university, course.id)
    largest = sorted(capacities, reverse=True)
    for faculty, needed in seats.items():
        if needed > sum(largest[:invigilators[faculty]]) * len(slot_ids):
            failures.append(f"faculty {faculty} seat-slots are insufficient")
    if sum(seats.values()) > sum(capacities) * len(slot_ids):
        failures.append("seat-slots are insufficient")
    for student in university.students:
        if len(student.course_ids) > len(slot_ids):
            failures.append(f"student {student.id} has more exams than slots")
            break
    return failures


# --------------------------------------------------------------------------- random schedules


def random_schedule(
    university, rng: Random, *, coverage=1.0, slot_pool=None, max_rooms=3, noise=0.0,
):
    """Random, usually invalid schedule. noise adds malformed ids and room lists."""
    slots = sorted(slot_pool if slot_pool is not None else LEGAL_SLOTS)
    rooms = [room.id for room in university.rooms]
    schedule = {}
    for course in university.courses:
        if rng.random() >= coverage:
            continue
        slot = rng.choice(slots)
        count = rng.randint(1, min(max_rooms, len(rooms))) if rooms else 0
        room_ids = list(rng.sample(rooms, count))
        if rng.random() < noise:
            kind = rng.randrange(5)
            if kind == 0:
                slot = rng.choice((-1, 17, 24, 27, 45, 55, 56, 999))
            elif kind == 1:
                room_ids = []
            elif kind == 2 and room_ids:
                room_ids.append(room_ids[0])
            elif kind == 3:
                room_ids.append(10_000 + rng.randrange(3))
            else:
                schedule[100_000 + course.id] = _assignment(slot, room_ids)
        schedule[course.id] = _assignment(slot, room_ids)
    return schedule


def _assignment(slot, room_ids):
    from core import ExamAssignment

    return ExamAssignment(slot, tuple(room_ids))
