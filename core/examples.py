"""Small deterministic instance for tests and UI development."""

from .models import Course, Department, ExamAssignment, Faculty, Room, Schedule, Student, University


def make_example() -> tuple[University, Schedule]:
    """Return a fresh four-exam timetable with a carryover and a split exam."""
    university = University(
        faculties=(Faculty(0, "Engineering", 2),),
        departments=(Department(0, "Computing", 0),),
        courses=(
            Course(0, "Programming", 0, 1, 4),
            Course(1, "Discrete Mathematics", 0, 1, 6),
            Course(2, "Algorithms", 0, 2, 4),
            Course(3, "Data Modeling", 0, 2, 2),
        ),
        students=(Student(0, 0, 1, (0, 1)), Student(1, 0, 2, (2, 3, 0))),
        rooms=(Room(0, "A", 1), Room(1, "B", 1)),
    )
    schedule = {
        0: ExamAssignment(0, (0, 1)),
        1: ExamAssignment(16, (0,)),
        2: ExamAssignment(12, (0,)),
        3: ExamAssignment(28, (0,)),
    }
    return university, schedule
