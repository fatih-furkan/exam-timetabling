"""Edge cases and violation details that the core unit tests do not pin down."""

import pytest

from core import (
    Course, Department, ExamAssignment, Faculty, PenaltyWeights, Room, Student, University,
    evaluate_schedule, make_example, validate_schedule,
)

WEEKDAYS = make_example()[0].weekday_timeslot_ids


def check(university, schedule, *, complete=False, allowed=WEEKDAYS):
    return validate_schedule(university, schedule, require_complete=complete, allowed_timeslot_ids=allowed)


def by_code(result, code):
    return [v for v in result.violations if v.code == code]


def two_faculties(invigilators=(1, 3), capacities=(1, 1, 1, 1)):
    return University(
        tuple(Faculty(i, f"F{i}", n) for i, n in enumerate(invigilators)),
        (Department(0, "D0", 0), Department(1, "D1", 1)),
        tuple(Course(i, f"C{i}", i % 2, 1, 2) for i in range(4)),
        (Student(0, 0, 1, (0, 2)), Student(1, 1, 1, (1, 3))),
        tuple(Room(i, f"R{i}", c) for i, c in enumerate(capacities)),
    )


def test_three_way_student_conflict_reports_every_pair():
    university = University(
        (Faculty(0, "F", 9),), (Department(0, "D", 0),),
        tuple(Course(i, f"C{i}", 0, 1, 2) for i in range(3)),
        (Student(0, 0, 1, (0, 1, 2)),),
        tuple(Room(i, f"R{i}", 1) for i in range(3)),
    )
    result = check(university, {i: ExamAssignment(5, (i,)) for i in range(3)})
    conflicts = by_code(result, "student_conflict")
    assert {frozenset(v.course_ids) for v in conflicts} == {
        frozenset(p) for p in ((0, 1), (0, 2), (1, 2))
    }
    assert all(v.timeslot_id == 5 for v in conflicts)


def test_invigilator_limits_are_separate_per_faculty_in_one_slot():
    university = two_faculties(invigilators=(1, 3))
    # Faculty 0 (courses 0, 2) uses 2 rooms; faculty 1 (courses 1, 3) uses 2 rooms.
    schedule = {0: ExamAssignment(0, (0,)), 2: ExamAssignment(1, (1,)),
                1: ExamAssignment(0, (2,)), 3: ExamAssignment(1, (3,))}
    assert check(university, schedule, complete=True).is_valid
    schedule[2] = ExamAssignment(0, (1,))
    result = check(university, schedule, complete=True)
    limits = by_code(result, "invigilator_limit")
    assert [(v.faculty_id, v.timeslot_id) for v in limits] == [(0, 0)]


def test_invigilator_limit_is_inclusive():
    university = two_faculties(invigilators=(2, 2))
    schedule = {0: ExamAssignment(0, (0, 1))}
    assert check(university, schedule).is_valid
    schedule = {0: ExamAssignment(0, (0, 1, 2))}
    assert [v.code for v in check(university, schedule).violations] == ["invigilator_limit"]


@pytest.mark.parametrize(("capacities", "valid"), [((2,), True), ((1,), False), ((1, 1), True)])
def test_capacity_boundary_is_inclusive(capacities, valid):
    university, _ = make_example()
    assert university.student_count_by_course[0] == 2
    rooms = tuple(Room(i, f"R{i}", c) for i, c in enumerate(capacities))
    university = University(university.faculties, university.departments, university.courses,
                            university.students, rooms)
    assert check(university, {0: ExamAssignment(0, tuple(range(len(capacities))))}).is_valid is valid


def test_violation_fields_are_filled():
    university, _ = make_example()
    result = check(university, {
        0: ExamAssignment(17, (0,)),
        1: ExamAssignment(0, (0,)),
        3: ExamAssignment(0, (0,)),
        42: ExamAssignment(0, (1,)),
    }, complete=True)
    found = {v.code: v for v in result.violations}
    assert found["disallowed_timeslot"].timeslot_id == 17
    assert found["disallowed_timeslot"].course_ids == (0,)
    assert found["insufficient_capacity"].course_ids == (0,)
    assert (found["room_conflict"].timeslot_id, found["room_conflict"].room_id) == (0, 0)
    assert set(found["room_conflict"].course_ids) == {1, 3}
    assert found["unknown_course"].course_ids == (42,)
    assert found["missing_course"].course_ids == (2,)
    assert all(v.message for v in result.violations)


def test_unknown_course_alone_is_only_reported_as_unknown():
    university, schedule = make_example()
    schedule[42] = ExamAssignment(999, ())
    result = check(university, schedule)
    assert [v.code for v in result.violations] == ["unknown_course"]


def test_closed_slot_does_not_create_room_or_invigilator_violations():
    university = two_faculties(invigilators=(0, 0))
    schedule = {0: ExamAssignment(17, (0,)), 1: ExamAssignment(17, (0,))}
    codes = [v.code for v in check(university, schedule).violations]
    assert codes == ["disallowed_timeslot", "disallowed_timeslot"]


def test_disallowed_but_legal_slot_still_checks_other_rules():
    university, _ = make_example()
    result = check(university, {0: ExamAssignment(20, (0,)), 1: ExamAssignment(20, (0,))})
    assert {v.code for v in result.violations} == {
        "disallowed_timeslot", "student_conflict", "room_conflict", "insufficient_capacity",
    }


def test_duplicate_room_consumes_one_invigilator_and_one_capacity():
    university = two_faculties(invigilators=(1, 1), capacities=(1, 1))
    result = check(university, {0: ExamAssignment(0, (0, 0))})
    assert [v.code for v in result.violations] == ["duplicate_room"]


def test_course_without_students_still_needs_a_room():
    university = University(
        (Faculty(0, "F", 1),), (Department(0, "D", 0),), (Course(0, "Empty", 0, 1, 2),), (),
        (Room(0, "R", 1),),
    )
    assert university.student_count_by_course[0] == 0
    assert university.conflicts_by_course[0] == frozenset()
    assert check(university, {0: ExamAssignment(0, (0,))}, complete=True).is_valid
    assert [v.code for v in check(university, {0: ExamAssignment(0, ())}).violations] == ["no_rooms"]
    assert evaluate_schedule(university, {0: ExamAssignment(0, (0,))}, PenaltyWeights()).total == 0


@pytest.mark.parametrize("allowed", [list(WEEKDAYS), tuple(WEEKDAYS), set(WEEKDAYS), range(0, 60)])
def test_allowed_slots_accept_any_collection(allowed):
    university, schedule = make_example()
    assert check(university, schedule, complete=True, allowed=allowed).is_valid


def test_same_room_in_different_slots_and_different_rooms_in_one_slot_are_fine():
    university = two_faculties(invigilators=(4, 4))
    schedule = {0: ExamAssignment(0, (0,)), 1: ExamAssignment(0, (1,)),
                2: ExamAssignment(1, (0,)), 3: ExamAssignment(1, (1,))}
    assert check(university, schedule, complete=True).is_valid


def test_zero_weights_give_zero_total_but_keep_raw_values():
    university, schedule = make_example()
    result = evaluate_schedule(university, schedule, PenaltyWeights(0, 0, 0, 0, 0))
    assert result.total == 0
    assert result.raw.squared_room_split == 1
