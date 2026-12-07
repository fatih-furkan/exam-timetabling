"""Hard constraint tests for full and partial exam timetables."""

from dataclasses import replace

import pytest

from core import (
    Course, Department, ExamAssignment, Faculty, Room, Student, University, UniversityConfig,
    generate_university, make_example, validate_schedule,
)


def check(university, schedule, *, complete=False, allowed=None):
    return validate_schedule(
        university, schedule, require_complete=complete,
        allowed_timeslot_ids=university.weekday_timeslot_ids if allowed is None else allowed,
    )


def codes(result):
    return {violation.code for violation in result.violations}


def test_example_is_complete_and_valid_with_a_split_exam():
    university, schedule = make_example()
    assert len(schedule) == len(university.courses)
    assert university.student_count_by_course[0] > max(room.capacity for room in university.rooms)
    assert len(schedule[0].room_ids) == 2
    assert check(university, schedule, complete=True).is_valid


@pytest.mark.parametrize("course_pair", [(0, 1), (0, 2)])
def test_student_conflict_includes_carryovers(course_pair):
    university, _ = make_example()
    left, right = course_pair
    rooms = (*university.rooms, Room(2, "C", 1))
    university = replace(university, faculties=(Faculty(0, "Engineering", 3),), rooms=rooms)
    result = check(university, {
        left: ExamAssignment(0, (0, 1)),
        right: ExamAssignment(0, (2,)),
    })
    assert codes(result) == {"student_conflict"}
    assert result.violations[0].course_ids == course_pair


def test_adjacent_years_can_overlap_without_a_common_student():
    university, _ = make_example()
    assert check(university, {1: ExamAssignment(0, (0,)), 2: ExamAssignment(0, (1,))}).is_valid


def test_room_overlap_is_independent_of_student_overlap():
    university, _ = make_example()
    result = check(university, {1: ExamAssignment(0, (0,)), 2: ExamAssignment(0, (0,))})
    assert codes(result) == {"room_conflict"}
    assert result.violations[0].room_id == 0
    assert check(university, {1: ExamAssignment(0, (0,)), 2: ExamAssignment(1, (0,))}).is_valid


@pytest.mark.parametrize(("rooms", "expected_codes"), [
    ((0,), {"insufficient_capacity"}),
    ((), {"no_rooms", "insufficient_capacity"}),
    ((0, 0), {"duplicate_room", "insufficient_capacity"}),
    ((0, 999), {"unknown_room", "insufficient_capacity"}),
])
def test_bad_allocations_cannot_supply_capacity(rooms, expected_codes):
    university, _ = make_example()
    assert codes(check(university, {0: ExamAssignment(0, rooms)})) == expected_codes


def test_invigilators_are_pooled_by_faculty_and_timeslot():
    university = University(
        (Faculty(0, "F0", 1), Faculty(1, "F1", 3)),
        (Department(0, "D0", 0), Department(1, "D1", 0), Department(2, "D2", 1)),
        tuple(Course(i, str(i), i, 1, 2) for i in range(3)),
        tuple(Student(i, i, 1, (i,)) for i in range(3)),
        tuple(Room(i, str(i), 1) for i in range(3)),
    )
    schedule = {i: ExamAssignment(0, (i,)) for i in range(3)}
    result = check(university, schedule, complete=True)
    assert codes(result) == {"invigilator_limit"}
    assert result.violations[0].faculty_id == 0
    schedule[1] = ExamAssignment(1, (1,))
    assert check(university, schedule, complete=True).is_valid


def test_split_exam_uses_one_invigilator_per_room():
    university, schedule = make_example()
    university = replace(university, faculties=(Faculty(0, "Engineering", 1),))
    assert codes(check(university, schedule, complete=True)) == {"invigilator_limit"}


@pytest.mark.parametrize("slot_id", [17, 24, 27, 45, 52, 55, -1, 100])
def test_invalid_slots_cannot_be_enabled(slot_id):
    university, _ = make_example()
    result = check(university, {1: ExamAssignment(slot_id, (0,))}, allowed={slot_id})
    assert codes(result) == {"disallowed_timeslot"}


@pytest.mark.parametrize("slot_id", [20, 23, 48, 51])
def test_saturday_requires_caller_permission(slot_id):
    university, _ = make_example()
    schedule = {1: ExamAssignment(slot_id, (0,))}
    assert codes(check(university, schedule)) == {"disallowed_timeslot"}
    assert check(university, schedule, allowed=university.all_timeslot_ids).is_valid
    assert codes(check(university, schedule, allowed=set())) == {"disallowed_timeslot"}


def test_missing_exams_are_reported_only_for_complete_validation():
    university, schedule = make_example()
    del schedule[2]
    assert check(university, schedule).is_valid
    result = check(university, schedule, complete=True)
    assert codes(result) == {"missing_course"}
    assert result.violations[0].course_ids == (2,)
    assert check(university, {}).is_valid


def test_unknown_course_never_replaces_a_known_course():
    university, schedule = make_example()
    schedule[999] = schedule.pop(2)
    assert codes(check(university, schedule, complete=True)) == {"unknown_course", "missing_course"}


def test_explicitly_unsatisfiable_instance_cannot_fit_any_exam():
    university = generate_university(UniversityConfig(
        faculty_count=1, departments_per_faculty=1, courses_per_year=1, students_per_year=(2, 2),
        room_capacities=(1,), invigilators_per_faculty=(0, 0),
    ), seed=3)
    assert all(university.student_count_by_course[course.id] > sum(
        room.capacity for room in university.rooms
    ) for course in university.courses)
    for slot in university.timeslots:
        assert codes(check(
            university, {0: ExamAssignment(slot.id, (0,))}, allowed=university.all_timeslot_ids,
        )) == {"insufficient_capacity", "invigilator_limit"}
