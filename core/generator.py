"""Generate reproducible synthetic university instances."""

from random import Random

from .config import UniversityConfig
from .models import Course, Department, Faculty, Room, Student, University


def generate_university(config: UniversityConfig, seed: int) -> University:
    rng = Random(seed)
    faculties = []
    departments = []
    courses = []
    students = []
    for faculty_id in range(config.faculty_count):
        faculties.append(Faculty(
            faculty_id, f"Faculty {faculty_id + 1}", rng.randint(*config.invigilators_per_faculty)
        ))
        for _ in range(config.departments_per_faculty):
            department_id = len(departments)
            departments.append(Department(department_id, f"Department {department_id + 1}", faculty_id))
            previous_year: tuple[int, ...] = ()
            for year in range(1, 5):
                first_id = len(courses)
                current_year = tuple(range(first_id, first_id + config.courses_per_year))
                for course_id in current_year:
                    courses.append(Course(
                        course_id, f"Course {course_id + 1}", department_id, year,
                        rng.randint(*config.course_credits),
                    ))
                for _ in range(rng.randint(*config.students_per_year)):
                    carryovers = ()
                    if previous_year and rng.random() < config.carryover_probability:
                        count = min(rng.randint(*config.carryover_course_count), len(previous_year))
                        carryovers = tuple(sorted(rng.sample(previous_year, count)))
                    students.append(Student(len(students), department_id, year, current_year + carryovers))
                previous_year = current_year

    rooms = tuple(
        Room(room_id, f"Room {room_id + 1}", capacity)
        for room_id, capacity in enumerate(config.room_capacities)
    )
    return University(tuple(faculties), tuple(departments), tuple(courses), tuple(students), rooms)
