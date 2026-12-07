"""Fixed university data and the mutable course-to-assignment schedule."""

from collections import Counter
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Mapping

from .conflicts import build_conflict_graph


@dataclass(frozen=True)
class Faculty:
    id: int
    name: str
    invigilator_count: int

    def __post_init__(self) -> None:
        if self.invigilator_count < 0:
            raise ValueError("invigilator_count must be non-negative")


@dataclass(frozen=True)
class Department:
    id: int
    name: str
    faculty_id: int


@dataclass(frozen=True)
class Course:
    id: int
    name: str
    department_id: int
    year: int
    credits: int

    def __post_init__(self) -> None:
        if not 1 <= self.year <= 4 or not 2 <= self.credits <= 6:
            raise ValueError("course year must be 1–4 and credits must be 2–6")


@dataclass(frozen=True)
class Student:
    id: int
    department_id: int
    year: int
    course_ids: tuple[int, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "course_ids", tuple(self.course_ids))
        if not 1 <= self.year <= 4:
            raise ValueError("student year must be 1–4")
        if len(set(self.course_ids)) != len(self.course_ids):
            raise ValueError(f"duplicate course registration for student {self.id}")


@dataclass(frozen=True)
class Room:
    id: int
    name: str
    capacity: int

    def __post_init__(self) -> None:
        if self.capacity <= 0:
            raise ValueError("room capacity must be positive")


@dataclass(frozen=True)
class TimeSlot:
    id: int
    day: int
    start_hour: int
    end_hour: int

    @property
    def is_saturday(self) -> bool:
        return self.day % 7 == 5


def build_timeslots() -> tuple[TimeSlot, ...]:
    """Return the 46 legal slots, including both Saturdays."""
    hours = ((9, 11), (11, 13), (14, 16), (16, 18))
    return tuple(
        TimeSlot(day * len(hours) + index, day, start, end)
        for day in range(14)
        if day % 7 != 6
        for index, (start, end) in enumerate(hours)
        if day % 7 != 4 or start != 11
    )


@dataclass(frozen=True)
class ExamAssignment:
    timeslot_id: int
    room_ids: tuple[int, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "room_ids", tuple(self.room_ids))


Schedule = dict[int, ExamAssignment]


@dataclass(frozen=True)
class University:
    faculties: tuple[Faculty, ...]
    departments: tuple[Department, ...]
    courses: tuple[Course, ...]
    students: tuple[Student, ...]
    rooms: tuple[Room, ...]
    timeslots: tuple[TimeSlot, ...] = field(init=False, default_factory=build_timeslots)
    faculties_by_id: Mapping[int, Faculty] = field(init=False, repr=False, compare=False)
    departments_by_id: Mapping[int, Department] = field(init=False, repr=False, compare=False)
    courses_by_id: Mapping[int, Course] = field(init=False, repr=False, compare=False)
    rooms_by_id: Mapping[int, Room] = field(init=False, repr=False, compare=False)
    timeslots_by_id: Mapping[int, TimeSlot] = field(init=False, repr=False, compare=False)
    weekday_timeslot_ids: frozenset[int] = field(init=False, repr=False, compare=False)
    all_timeslot_ids: frozenset[int] = field(init=False, repr=False, compare=False)
    students_by_course: Mapping[int, tuple[int, ...]] = field(init=False, repr=False, compare=False)
    student_count_by_course: Mapping[int, int] = field(init=False, repr=False, compare=False)
    faculty_by_course: Mapping[int, int] = field(init=False, repr=False, compare=False)
    conflicts_by_course: Mapping[int, frozenset[int]] = field(init=False, repr=False, compare=False)
    conflict_weights: Mapping[tuple[int, int], int] = field(init=False, repr=False, compare=False)
    _enrollment_groups_by_course: Mapping[int, tuple[tuple[int, int], ...]] = field(
        init=False, repr=False, compare=False
    )

    def __post_init__(self) -> None:
        indexed_names = {
            "faculties": "faculties_by_id",
            "departments": "departments_by_id",
            "courses": "courses_by_id",
            "students": None,
            "rooms": "rooms_by_id",
            "timeslots": "timeslots_by_id",
        }
        for name, index_name in indexed_names.items():
            items = tuple(getattr(self, name))
            lookup = {item.id: item for item in items}
            if len(lookup) != len(items):
                raise ValueError(f"duplicate ID in {name}")
            object.__setattr__(self, name, items)
            if index_name is not None:
                object.__setattr__(self, index_name, MappingProxyType(lookup))

        for department in self.departments:
            if department.faculty_id not in self.faculties_by_id:
                raise ValueError(f"unknown faculty for department {department.id}")

        courses_by_cohort: dict[tuple[int, int], set[int]] = {}
        faculty_by_course = {}
        for course in self.courses:
            department = self.departments_by_id.get(course.department_id)
            if department is None:
                raise ValueError(f"unknown department for course {course.id}")
            faculty_by_course[course.id] = department.faculty_id
            courses_by_cohort.setdefault((course.department_id, course.year), set()).add(course.id)

        enrollments: dict[int, list[int]] = {course.id: [] for course in self.courses}
        enrollment_counts: Counter[tuple[int, ...]] = Counter()
        for student in self.students:
            department_id = student.department_id
            if department_id not in self.departments_by_id:
                raise ValueError(f"unknown department for student {student.id}")
            required = courses_by_cohort.get((department_id, student.year), set())
            registered = set(student.course_ids)
            if not required.issubset(registered):
                raise ValueError(f"missing required courses for student {student.id}")
            previous = courses_by_cohort.get((department_id, student.year - 1), set())
            carryovers = registered - required
            if len(carryovers) > 2 or not carryovers.issubset(previous):
                raise ValueError(f"invalid previous-year registration for student {student.id}")
            enrollment_counts[tuple(sorted(registered))] += 1
            for course_id in student.course_ids:
                enrollments[course_id].append(student.id)

        conflicts, weights = build_conflict_graph(self.courses_by_id, self.students)
        groups_by_course: dict[int, list[tuple[int, int]]] = {
            course_id: [] for course_id in self.courses_by_id
        }
        for group_id, (course_ids, student_count) in enumerate(enrollment_counts.items()):
            group = (group_id, student_count)
            for course_id in course_ids:
                groups_by_course[course_id].append(group)

        object.__setattr__(self, "weekday_timeslot_ids", frozenset(
            slot.id for slot in self.timeslots if not slot.is_saturday
        ))
        object.__setattr__(self, "all_timeslot_ids", frozenset(self.timeslots_by_id))
        object.__setattr__(self, "students_by_course", MappingProxyType({
            course_id: tuple(ids) for course_id, ids in enrollments.items()
        }))
        object.__setattr__(self, "student_count_by_course", MappingProxyType({
            course_id: len(ids) for course_id, ids in enrollments.items()
        }))
        object.__setattr__(self, "faculty_by_course", MappingProxyType(faculty_by_course))
        object.__setattr__(self, "conflicts_by_course", MappingProxyType(conflicts))
        object.__setattr__(self, "conflict_weights", MappingProxyType(weights))
        object.__setattr__(self, "_enrollment_groups_by_course", MappingProxyType({
            course_id: tuple(groups) for course_id, groups in groups_by_course.items()
        }))
