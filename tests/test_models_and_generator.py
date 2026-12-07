"""Synthetic data invariants, derived indexes and shared result models."""

from dataclasses import replace
from itertools import combinations

import pytest

from core import (
    Course, Department, ExamAssignment, OptimizationResult, OptimizationStep, PenaltyWeights,
    Room, SolverConfig, Student, UniversityConfig, generate_university, make_example,
)


def test_timeslot_calendar_and_weekday_subset():
    university, _ = make_example()
    assert len(university.all_timeslot_ids) == 46
    assert len(university.weekday_timeslot_ids) == 38
    for day in range(14):
        slots = [slot for slot in university.timeslots if slot.day == day]
        expected = [(9, 11), (11, 13), (14, 16), (16, 18)]
        if day % 7 == 4:
            expected.remove((11, 13))
        if day % 7 == 6:
            expected.clear()
        assert [(slot.start_hour, slot.end_hour) for slot in slots] == expected
        assert all(slot.is_saturday == (day % 7 == 5) for slot in slots)


def test_seed_determinism_and_default_shape():
    config = UniversityConfig()
    first = generate_university(config, seed=123)
    assert first == generate_university(config, seed=123)
    assert first != generate_university(config, seed=124)
    assert len(first.faculties) == 3
    assert len(first.departments) == 6
    assert len(first.courses) == 144
    assert tuple(room.capacity for room in first.rooms) == config.room_capacities
    assert all(3 <= faculty.invigilator_count <= 5 for faculty in first.faculties)
    for department in first.departments:
        for year in range(1, 5):
            assert sum(c.department_id == department.id and c.year == year for c in first.courses) == 6
            assert 25 <= sum(s.department_id == department.id and s.year == year for s in first.students) <= 120


@pytest.mark.parametrize("probability", [0.0, 1.0])
def test_registrations_are_mandatory_and_only_carry_over_from_previous_year(probability):
    config = UniversityConfig(
        faculty_count=2, departments_per_faculty=2, courses_per_year=2, students_per_year=(3, 3),
        carryover_probability=probability, carryover_course_count=(2, 2),
    )
    university = generate_university(config, seed=1)
    for student in university.students:
        own_courses = {course.id for course in university.courses
                       if course.department_id == student.department_id and course.year == student.year}
        previous_courses = {course.id for course in university.courses
                            if course.department_id == student.department_id and course.year == student.year - 1}
        expected = own_courses | previous_courses if probability else own_courses
        assert set(student.course_ids) == expected


def test_single_course_year_caps_carryover_at_available_courses():
    config = UniversityConfig(
        courses_per_year=1, students_per_year=(1, 1), carryover_probability=1, carryover_course_count=(2, 2)
    )
    university = generate_university(config, seed=1)
    assert all(len(student.course_ids) == (1 if student.year == 1 else 2)
               for student in university.students)


def test_graph_and_enrollment_indexes_match_individual_registrations():
    university, _ = make_example()
    another_student = Student(2, 0, 1, (0, 1))
    university = replace(university, students=(*university.students, another_student))
    for course in university.courses:
        expected = tuple(student.id for student in university.students if course.id in student.course_ids)
        assert university.students_by_course[course.id] == expected
        assert university.student_count_by_course[course.id] == len(expected)
        assert university.faculty_by_course[course.id] == 0
    for left, right in combinations(university.courses_by_id, 2):
        shared = len(set(university.students_by_course[left]) & set(university.students_by_course[right]))
        assert university.conflict_weights.get((left, right), 0) == shared
        assert (right in university.conflicts_by_course[left]) == bool(shared)
        assert (left in university.conflicts_by_course[right]) == bool(shared)
    assert university.conflict_weights[0, 1] == 2
    assert university.conflict_weights[0, 2] == 1
    with pytest.raises(TypeError):
        university.student_count_by_course[0] = 500


@pytest.mark.parametrize("changes", [
    {"courses_per_year": 0}, {"students_per_year": (2, 1)}, {"carryover_probability": 1.01},
    {"carryover_course_count": (1, 3)}, {"course_credits": (1, 6)}, {"room_capacities": (0,)},
    {"invigilators_per_faculty": (-1, 2)},
])
def test_invalid_generator_configs_are_rejected(changes):
    with pytest.raises(ValueError):
        UniversityConfig(**changes)


@pytest.mark.parametrize("kwargs", [
    {"same_day_pairs": -1}, {"saturday_exams": float("inf")}, {"daily_credit_limit": -1},
    {"preparation_days_by_credit": (1, 2)}, {"preparation_days_by_credit": (0, 0, 0, -1, 0)},
])
def test_invalid_penalty_configs_are_rejected(kwargs):
    with pytest.raises(ValueError):
        PenaltyWeights(**kwargs)


@pytest.mark.parametrize("kwargs", [
    {"algorithm": "unsupported"}, {"greedy_attempts": 0}, {"iterations": -1},
    {"initial_temperature": 0}, {"cooling_rate": 1}, {"minimum_temperature": 101},
])
def test_invalid_solver_configs_are_rejected(kwargs):
    with pytest.raises(ValueError):
        SolverConfig(**kwargs)


def test_invalid_university_references_and_registrations_are_rejected():
    university, _ = make_example()
    with pytest.raises(ValueError, match="duplicate ID"):
        replace(university, rooms=(*university.rooms, Room(0, "Duplicate", 2)))
    with pytest.raises(ValueError, match="unknown faculty"):
        replace(university, departments=(Department(0, "Invalid", 42),))
    with pytest.raises(ValueError, match="unknown department"):
        replace(university, courses=(Course(10, "Invalid", 42, 1, 2),))
    with pytest.raises(ValueError, match="missing required courses"):
        replace(university, students=(Student(0, 0, 1, (0,)),))
    with pytest.raises(ValueError, match="invalid previous-year registration"):
        replace(university, students=(Student(0, 0, 1, (0, 1, 2)),))
    with pytest.raises(ValueError, match="invalid previous-year registration"):
        replace(university, students=(Student(0, 0, 1, (0, 1, 876)),))


def test_schedule_copies_and_result_snapshots_are_independent():
    _, schedule = make_example()
    copy = schedule.copy()
    snapshot = OptimizationStep(0, 20, 20, schedule)
    history = [snapshot]
    result = OptimizationResult(True, 0.1, 1, schedule=schedule, history=history)
    room_ids = [0]
    schedule[0] = ExamAssignment(1, room_ids)
    room_ids.append(1)
    history.clear()
    assert schedule[0].room_ids == (0,)
    assert copy[0].room_ids == (0, 1)
    assert result.schedule == snapshot.schedule == copy
    assert result.history == (snapshot,)
    with pytest.raises(TypeError):
        result.schedule[0] = schedule[0]
    assert make_example()[1] == copy


def test_solvers_can_share_an_immutable_initial_schedule():
    _, schedule = make_example()
    expected = schedule.copy()
    hill_climbing = SolverConfig(algorithm="hill_climbing", initial_schedule=schedule)
    annealing = replace(hill_climbing, algorithm="simulated_annealing")
    schedule.clear()
    assert hill_climbing.initial_schedule == annealing.initial_schedule == expected
    working_schedule = dict(annealing.initial_schedule)
    working_schedule.pop(0)
    assert annealing.initial_schedule == expected
    assert SolverConfig().initial_schedule is None
