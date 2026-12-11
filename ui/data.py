"""Read-only views of a University and a Schedule that several tabs need.

Nothing here scores or validates: penalties come from ``core.evaluate_schedule``.
"""

from collections import defaultdict
from typing import Mapping

from core import ExamAssignment, TimeSlot, University

SESSIONS = ((9, 11), (11, 13), (14, 16), (16, 18))


def year_label(year: int) -> str:
    return "1re année" if year == 1 else f"{year}e année"


def cohort_label(university: University, course_id: int) -> str:
    course = university.courses_by_id[course_id]
    department = university.departments_by_id[course.department_id]
    return f"{department.name}, {year_label(course.year)}"


def exam_days(university: University) -> list[int]:
    """Calendar days that hold at least one legal session (Sundays are absent)."""
    return sorted({slot.day for slot in university.timeslots})


def slot_at(university: University) -> dict[tuple[int, int], TimeSlot]:
    """``(day, start_hour)`` → TimeSlot for the legal sessions only."""
    return {(slot.day, slot.start_hour): slot for slot in university.timeslots}


def exams_by_slot(schedule: Mapping[int, ExamAssignment]) -> dict[int, list[int]]:
    grouped: dict[int, list[int]] = defaultdict(list)
    for course_id, assignment in schedule.items():
        grouped[assignment.timeslot_id].append(course_id)
    return grouped


def cohort_courses(university: University, department_id: int, year: int) -> set[int]:
    return {
        course.id for course in university.courses
        if course.department_id == department_id and course.year == year
    }


def same_day_counts(
    university: University, schedule: Mapping[int, ExamAssignment], course_ids: set[int]
) -> dict[int, int]:
    """Number of the given exams on each day (only days with at least one)."""
    counts: dict[int, int] = defaultdict(int)
    for course_id in course_ids:
        if course_id in schedule:
            counts[university.timeslots_by_id[schedule[course_id].timeslot_id].day] += 1
    return dict(counts)


def moved_exams(
    before: Mapping[int, ExamAssignment] | None, after: Mapping[int, ExamAssignment]
) -> set[int]:
    """Exams whose session or rooms differ between two snapshots (new ones count as moved)."""
    if before is None:
        return set()
    return {course_id for course_id, assignment in after.items() if before.get(course_id) != assignment}


def saturday_exam_count(university: University, schedule: Mapping[int, ExamAssignment]) -> int:
    return sum(
        1 for assignment in schedule.values()
        if university.timeslots_by_id[assignment.timeslot_id].is_saturday
    )
