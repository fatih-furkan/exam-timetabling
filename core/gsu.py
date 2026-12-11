"""Build the Galatasaray University fall 2026–2027 planning scenario."""

import json
from pathlib import Path
from random import Random

from .models import Course, Department, Faculty, Room, Student, University


_CATALOG = Path(__file__).with_name("data") / "gsu_fall_2026.json"
_ROOM_RANGES = (
    ("I", 100, 120), ("I", 200, 220), ("H", 200, 210), ("H", 300, 310),
    ("H", 400, 404), ("G", 101, 102), ("G", 201, 202),
)
_LARGE_ROOMS = {"H400", "H401", "I100"}
_EXCLUDED_ROOMS = {f"I{number}" for start in (116, 216) for number in range(start, start + 5)}
_ROOM_NAMES = tuple(
    f"{building}{number}"
    for building, first, last in _ROOM_RANGES
    for number in range(first, last + 1)
)


def make_gsu(
    seed: int,
    *,
    students_per_year: tuple[int, int] = (30, 47),
    carryover_probability: float = 0.15,
) -> University:
    """Keep curriculum and resources fixed and generate enrollment for the given seed."""
    lower, upper = students_per_year
    if not 1 <= lower <= upper:
        raise ValueError("invalid cohort size range")
    if not 0 <= carryover_probability <= 1:
        raise ValueError("carryover probability must be in [0, 1]")

    data = json.loads(_CATALOG.read_text(encoding="utf-8"))
    rng = Random(seed)
    faculties: list[Faculty] = []
    departments: list[Department] = []
    courses: list[Course] = []
    students: list[Student] = []
    for faculty_id, entry in enumerate(data["faculties"]):
        faculties.append(Faculty(faculty_id, entry["name"], entry["research_assistants"]))
        for program in entry["programs"]:
            department_id = len(departments)
            departments.append(Department(department_id, program["name"], faculty_id))
            courses_by_year: dict[int, list[int]] = {year: [] for year in range(1, 5)}
            for record in program["courses"]:
                course_id = len(courses)
                year = record["year"]
                courses.append(Course(
                    course_id, f"{record['code']} · {record['name']}",
                    department_id, year, record["ects"],
                ))
                courses_by_year[year].append(course_id)
            previous: tuple[int, ...] = ()
            for year, course_ids in courses_by_year.items():
                current = tuple(course_ids)
                for _ in range(rng.randint(lower, upper)):
                    carryovers = ()
                    if previous and rng.random() < carryover_probability:
                        count = min(rng.randint(1, 2), len(previous))
                        carryovers = tuple(sorted(rng.sample(previous, count)))
                    students.append(Student(len(students), department_id, year, current + carryovers))
                previous = current

    rooms = tuple(
        Room(room_id, name, 50 if name in _LARGE_ROOMS else 20 + room_id % 6)
        for room_id, name in enumerate(_ROOM_NAMES)
        if name not in _EXCLUDED_ROOMS
    )
    return University(tuple(faculties), tuple(departments), tuple(courses), tuple(students), rooms)
