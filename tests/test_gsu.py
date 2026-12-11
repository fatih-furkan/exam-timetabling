"""Verify the GSÜ catalog-backed scenario and its room and cohort rules."""

from collections import Counter

from core import ExamAssignment, PenaltyWeights, evaluate_schedule
from core.gsu import make_gsu


def test_gsu_catalog_resources_and_enrollment_are_reproducible():
    university = make_gsu(42)
    assert university == make_gsu(42)
    assert university.students != make_gsu(43).students
    assert [faculty.invigilator_count for faculty in university.faculties] == [14, 15, 12, 14, 11]
    assert len(university.departments) == 12
    assert len(university.courses) == 211
    assert any(course.name.startswith("INF444 ·") for course in university.courses)
    assert any(course.name.startswith("MAT101 ·") and course.credits == 8 for course in university.courses)
    assert not any(course.name.startswith(("ING116-A", "ING116-B", "SOC403")) for course in university.courses)

    cohorts = Counter((student.department_id, student.year) for student in university.students)
    assert len(cohorts) == 48
    assert all(30 <= size <= 47 for size in cohorts.values())
    rooms = {room.name: room.capacity for room in university.rooms}
    assert set(rooms) == {
        *(f"I{n}" for n in range(100, 116)), *(f"I{n}" for n in range(200, 216)),
        *(f"H{n}" for n in range(200, 211)), *(f"H{n}" for n in range(300, 311)),
        "H400", "H401", "H402", "H403", "H404", "G101", "G102", "G201", "G202",
    }
    assert {name for name, capacity in rooms.items() if capacity == 50} == {
        "H400", "H401", "I100",
    }
    assert all(20 <= capacity <= 25 for capacity in rooms.values() if capacity != 50)


def test_gsu_eight_ects_counts_only_on_multi_exam_days_and_uses_top_preparation_band():
    university = make_gsu(42, carryover_probability=0)
    first, second = (
        next(course for course in university.courses if course.name.startswith(code))
        for code in ("MAT131 ·", "MAT101 ·")
    )
    schedule = {first.id: ExamAssignment(0, (0,)), second.id: ExamAssignment(4, (0,))}
    cohort = university.student_count_by_course[second.id]
    score = evaluate_schedule(university, schedule, PenaltyWeights()).raw
    assert score.same_day_credit_load == 0
    assert score.missing_preparation_days == 2 * cohort
    schedule[second.id] = ExamAssignment(1, (0,))
    assert evaluate_schedule(university, schedule, PenaltyWeights()).raw.same_day_credit_load == 22 * cohort
