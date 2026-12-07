"""Validate full or partial schedules against hard constraints."""

from collections import Counter, defaultdict
from typing import Collection, Mapping

from .models import ExamAssignment, University
from .results import ValidationResult, Violation


def validate_schedule(
    university: University,
    schedule: Mapping[int, ExamAssignment],
    *,
    require_complete: bool,
    allowed_timeslot_ids: Collection[int],
) -> ValidationResult:
    violations: list[Violation] = []
    courses_by_slot: dict[int, set[int]] = defaultdict(set)
    room_owners: dict[tuple[int, int], int] = {}
    faculty_room_counts: Counter[tuple[int, int]] = Counter()

    for course_id, assignment in schedule.items():
        if course_id not in university.courses_by_id:
            violations.append(Violation("unknown_course", f"Unknown course {course_id}.", (course_id,)))
            continue
        slot_id = assignment.timeslot_id
        known_slot = slot_id in university.timeslots_by_id
        if not known_slot or slot_id not in allowed_timeslot_ids:
            violations.append(Violation(
                "disallowed_timeslot", f"Timeslot {slot_id} is unavailable.", (course_id,), slot_id
            ))
        if known_slot:
            scheduled_courses = courses_by_slot[slot_id]
            for other_id in sorted(scheduled_courses & university.conflicts_by_course[course_id]):
                violations.append(Violation(
                    "student_conflict", f"Courses {other_id} and {course_id} share students.",
                    (other_id, course_id), slot_id
                ))
            scheduled_courses.add(course_id)

        if not assignment.room_ids:
            violations.append(Violation("no_rooms", "No rooms assigned.", (course_id,), slot_id))
        seen_rooms: set[int] = set()
        capacity = 0
        for room_id in assignment.room_ids:
            if room_id in seen_rooms:
                violations.append(Violation(
                    "duplicate_room", f"Room {room_id} is repeated.", (course_id,), slot_id, room_id
                ))
                continue
            seen_rooms.add(room_id)
            room = university.rooms_by_id.get(room_id)
            if room is None:
                violations.append(Violation(
                    "unknown_room", f"Unknown room {room_id}.", (course_id,), slot_id, room_id
                ))
                continue
            capacity += room.capacity
            if known_slot:
                owner = room_owners.setdefault((slot_id, room_id), course_id)
                if owner != course_id:
                    violations.append(Violation(
                        "room_conflict", f"Room {room_id} is already used by course {owner}.",
                        (owner, course_id), slot_id, room_id
                    ))
                faculty_room_counts[slot_id, university.faculty_by_course[course_id]] += 1

        enrollment = university.student_count_by_course[course_id]
        if capacity < enrollment:
            violations.append(Violation(
                "insufficient_capacity", f"Room capacity {capacity} is below enrollment {enrollment}.",
                (course_id,), slot_id
            ))

    for (slot_id, faculty_id), count in faculty_room_counts.items():
        limit = university.faculties_by_id[faculty_id].invigilator_count
        if count > limit:
            violations.append(Violation(
                "invigilator_limit", f"Faculty {faculty_id} needs {count} invigilators and has {limit}.",
                timeslot_id=slot_id, faculty_id=faculty_id
            ))

    if require_complete:
        for course_id in sorted(university.courses_by_id.keys() - schedule.keys()):
            violations.append(Violation("missing_course", "No exam assigned.", (course_id,)))

    return ValidationResult(tuple(violations))
